package com.overworldreborn.entity;

import java.util.ArrayList;
import java.util.Iterator;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.function.Consumer;

import net.minecraft.core.BlockPos;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;

/**
 * Timed crystal eruptions and the invisible walls of the crystal cage. The crystals themselves are 3D effects,
 * not blocks, so nothing is left on the floor to trip the boss's legs; only the cage puts barrier blocks behind
 * its crystals for a few seconds, and those are cleared on expiry, on death and after a reload.
 */
final class ColossusHazards {
	/** One crystal that bursts out of the floor after {@code delay} ticks. */
	static final class Spike {
		final Vec3 at;
		final float damage, size, tilt, yaw;
		final int life;
		int delay;

		Spike(Vec3 at, int delay, float damage, float size, float tilt, float yaw, int life) {
			this.at = at;
			this.delay = delay;
			this.damage = damage;
			this.size = size;
			this.tilt = tilt;
			this.yaw = yaw;
			this.life = life;
		}
	}

	private static final int LIMIT = 260;
	private final List<Spike> pending = new ArrayList<>();
	private final Map<BlockPos, Integer> barriers = new LinkedHashMap<>();
	/** Bases of the resonance pillars, whose crowns must not be smashed. */
	private final List<BlockPos> pylons;

	ColossusHazards(List<BlockPos> pylons) {
		this.pylons = pylons;
	}

	void spike(Vec3 at, int delay, float damage, float size, float tilt, float yaw, int life) {
		if (this.pending.size() < LIMIT) this.pending.add(new Spike(at, Math.max(0, delay), damage, size, tilt, yaw, life));
	}

	/** An invisible wall block (the cage). Skipped where something solid already stands. */
	void barrier(ServerLevel level, BlockPos pos, int life) {
		BlockState here = level.getBlockState(pos);
		if (!here.isAir() && !here.canBeReplaced()) return;
		level.setBlock(pos, Blocks.BARRIER.defaultBlockState(), Block.UPDATE_ALL);
		this.barriers.put(pos.immutable(), life);
	}

	void tick(ServerLevel level, AABB bossBox, Consumer<Spike> erupt) {
		List<Spike> due = new ArrayList<>();      // erupt after the loop: damage may kill the boss and clear this list
		Iterator<Spike> it = this.pending.iterator();
		while (it.hasNext()) {
			Spike s = it.next();
			if (s.delay-- > 0) continue;
			due.add(s);
			it.remove();
		}
		Iterator<Map.Entry<BlockPos, Integer>> walls = this.barriers.entrySet().iterator();
		while (walls.hasNext()) {
			Map.Entry<BlockPos, Integer> e = walls.next();
			int left = e.getValue() - 1;
			if (left > 0) {
				e.setValue(left);
				continue;
			}
			removeBarrier(level, e.getKey());
			walls.remove();
		}
		this.crushNatural(level, bossBox);
		for (Spike s : due) erupt.accept(s);
	}

	/** Amethyst buds and clusters that grew in the arena by themselves break under the boss's feet. */
	private void crushNatural(ServerLevel level, AABB box) {
		for (BlockPos p : BlockPos.betweenClosed(BlockPos.containing(box.minX, box.minY, box.minZ), BlockPos.containing(box.maxX, box.maxY, box.maxZ))) {
			BlockState state = level.getBlockState(p);
			boolean bud = state.is(Blocks.AMETHYST_CLUSTER) || state.is(Blocks.LARGE_AMETHYST_BUD) || state.is(Blocks.MEDIUM_AMETHYST_BUD) || state.is(Blocks.SMALL_AMETHYST_BUD);
			if (!bud || this.pylons.contains(p.below(2))) continue;
			level.removeBlock(p, false);
			level.levelEvent(2001, p, Block.getId(state));
		}
	}

	private static void removeBarrier(ServerLevel level, BlockPos pos) {
		if (level.getBlockState(pos).is(Blocks.BARRIER)) level.removeBlock(pos, false);
	}

	void clear(ServerLevel level) {
		for (BlockPos p : this.barriers.keySet()) removeBarrier(level, p);
		this.barriers.clear();
		this.pending.clear();
	}

	int pendingCount() {
		return this.pending.size();
	}

	List<BlockPos> barrierPositions() {
		return new ArrayList<>(this.barriers.keySet());
	}

	/** Walls left over from before a reload come down almost at once. */
	void restore(List<BlockPos> positions) {
		for (BlockPos p : positions) this.barriers.put(p, 5);
	}
}
