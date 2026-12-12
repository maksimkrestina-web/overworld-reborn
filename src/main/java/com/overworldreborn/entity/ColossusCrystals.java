package com.overworldreborn.entity;

import java.util.ArrayList;
import java.util.Iterator;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.function.BiConsumer;

import com.overworldreborn.registry.ModSounds;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.properties.BlockStateProperties;
import net.minecraft.world.phys.AABB;

/**
 * Every block the Colossus puts into the world during an attack. All of them are temporary: they shatter a few
 * seconds after they appear, when the boss walks into them, and when it dies, so the arena never clogs up.
 */
final class ColossusCrystals {
	private static final Block[] STAGES = {Blocks.SMALL_AMETHYST_BUD, Blocks.MEDIUM_AMETHYST_BUD, Blocks.LARGE_AMETHYST_BUD, Blocks.AMETHYST_CLUSTER};
	private static final int LIMIT = 220;

	private static final class Growth {
		final BlockPos pos;
		final int life;
		final float damage;
		int delay;
		int stage;

		Growth(BlockPos pos, int delay, float damage, int life) {
			this.pos = pos;
			this.delay = delay;
			this.damage = damage;
			this.life = life;
		}
	}

	private final List<Growth> growing = new ArrayList<>();
	/** Finished blocks and the ticks they have left. */
	private final Map<BlockPos, Integer> standing = new LinkedHashMap<>();

	/** Bases of the resonance pillars: their crowns are not to be smashed. */
	private final List<BlockPos> pylons;

	ColossusCrystals(List<BlockPos> pylons) {
		this.pylons = pylons;
	}

	private static boolean isCrystal(BlockState state) {
		for (Block stage : STAGES) if (state.is(stage)) return true;
		return false;
	}

	private static boolean isFree(ServerLevel level, BlockPos p) {
		BlockState here = level.getBlockState(p);
		return (here.isAir() || here.canBeReplaced()) && here.getFluidState().isEmpty();
	}

	/**
	 * Grows a crystal on the floor at or next to {@code pos}. A positive {@code damage} marks it as a spike:
	 * red sparks warn during the delay and whoever stands there when it bursts out is hit.
	 */
	void grow(ServerLevel level, BlockPos pos, int delay, float damage, int life, AABB bossBox) {
		if (this.growing.size() + this.standing.size() >= LIMIT) return;
		for (int dy : new int[] {0, 1, -1}) {
			BlockPos p = pos.above(dy);
			if (isFree(level, p) && level.getBlockState(p.below()).isFaceSturdy(level, p.below(), Direction.UP)) {
				if (new AABB(p).intersects(bossBox) && damage <= 0) return;   // never under its own feet
				if (this.standing.containsKey(p)) return;
				this.growing.add(new Growth(p.immutable(), delay, damage, life));
				return;
			}
		}
	}

	/** A solid amethyst block (cage walls). */
	void raise(ServerLevel level, BlockPos pos, int life) {
		if (!isFree(level, pos)) return;
		level.setBlock(pos, Blocks.AMETHYST_BLOCK.defaultBlockState(), Block.UPDATE_ALL);
		this.standing.put(pos.immutable(), life);
		Abilities.fx(level, ParticleTypes.END_ROD, pos.getX() + 0.5, pos.getY() + 0.5, pos.getZ() + 0.5, 3, 0.3, 0.3, 0.3, 0.03);
	}

	/** {@code hurt} is called with the block space and the damage when a spike bursts out. */
	void tick(ServerLevel level, AABB bossBox, int age, BiConsumer<AABB, Float> hurt) {
		List<Growth> burst = new ArrayList<>();   // hurt afterwards: the damage may come back and clear these lists
		Iterator<Growth> it = this.growing.iterator();
		while (it.hasNext()) {
			Growth g = it.next();
			if (g.delay > 0) {
				g.delay--;
				if (g.damage > 0 && g.delay % 4 == 0) {
					Abilities.fx(level, Abilities.dust(0xFF3060, 1.2f), g.pos.getX() + 0.5, g.pos.getY() + 0.1, g.pos.getZ() + 0.5, 3, 0.25, 0, 0.25, 0);
				}
				continue;
			}
			if (age % 2 != 0) continue;
			BlockState cur = level.getBlockState(g.pos);
			if (g.stage > 0 ? !cur.is(STAGES[g.stage - 1]) : !isFree(level, g.pos)) {   // broken or taken: give up
				it.remove();
				continue;
			}
			level.setBlock(g.pos, STAGES[g.stage].defaultBlockState().setValue(BlockStateProperties.FACING, Direction.UP), Block.UPDATE_ALL);
			g.stage++;
			if (g.stage == STAGES.length) {
				level.playSound(null, g.pos, ModSounds.CRYSTAL_GROW, SoundSource.HOSTILE, 0.8f, 0.8f + level.getRandom().nextFloat() * 0.4f);
				Abilities.fx(level, ParticleTypes.END_ROD, g.pos.getX() + 0.5, g.pos.getY() + 0.8, g.pos.getZ() + 0.5, 3, 0.2, 0.3, 0.2, 0.04);
				if (g.damage > 0) burst.add(g);
				this.standing.put(g.pos, g.life);
				it.remove();
			}
		}

		Iterator<Map.Entry<BlockPos, Integer>> old = this.standing.entrySet().iterator();
		while (old.hasNext()) {
			Map.Entry<BlockPos, Integer> e = old.next();
			int left = e.getValue() - 1;
			if (left > 0) {
				e.setValue(left);
				continue;
			}
			shatter(level, e.getKey(), true);
			old.remove();
		}

		this.crush(level, bossBox);
		for (Growth g : burst) hurt.accept(new AABB(g.pos).inflate(0.4, 1.0, 0.4), g.damage);
	}

	/** The boss smashes every bud and cluster it touches (its own and natural ones) and its own cage walls. */
	void crush(ServerLevel level, AABB box) {
		for (BlockPos p : BlockPos.betweenClosed(BlockPos.containing(box.minX, box.minY, box.minZ), BlockPos.containing(box.maxX, box.maxY, box.maxZ))) {
			BlockState state = level.getBlockState(p);
			if (isCrystal(state) && !this.pylons.contains(p.below(2))) {
				shatter(level, p, false);
				this.standing.remove(p);
			} else if (state.is(Blocks.AMETHYST_BLOCK) && this.standing.containsKey(p)) {
				shatter(level, p, true);
				this.standing.remove(p);
			}
		}
	}

	private static void shatter(ServerLevel level, BlockPos pos, boolean solidToo) {
		BlockState state = level.getBlockState(pos);
		if (!isCrystal(state) && !(solidToo && state.is(Blocks.AMETHYST_BLOCK))) return;
		level.removeBlock(pos, false);
		level.levelEvent(2001, pos, Block.getId(state));   // break particles and sound, no drops
	}

	void crumbleAll(ServerLevel level) {
		for (Growth g : this.growing) if (g.stage > 0) shatter(level, g.pos, false);
		for (BlockPos p : this.standing.keySet()) shatter(level, p, true);
		this.growing.clear();
		this.standing.clear();
	}

	/** Positions that currently hold one of our blocks, for saving. */
	List<BlockPos> positions() {
		List<BlockPos> list = new ArrayList<>(this.standing.keySet());
		for (Growth g : this.growing) if (g.stage > 0) list.add(g.pos);
		return list;
	}

	/** After loading a world, leftovers shatter shortly. */
	void restore(List<BlockPos> positions) {
		for (BlockPos p : positions) this.standing.put(p, 40);
	}
}
