package com.overworldreborn.bosstest;

import java.io.IOException;
import java.lang.reflect.Field;
import java.lang.reflect.Method;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayDeque;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.Deque;
import java.util.List;
import java.util.Map;
import java.util.TreeMap;

import com.overworldreborn.entity.Colossus;
import com.overworldreborn.entity.RebornBoss;
import com.overworldreborn.entity.fx.ColossusFx;
import com.overworldreborn.entity.fx.HeaveBlock;
import com.overworldreborn.registry.ModEntities;
import net.fabricmc.api.ModInitializer;
import net.fabricmc.fabric.api.event.lifecycle.v1.ServerLifecycleEvents;
import net.fabricmc.fabric.api.event.lifecycle.v1.ServerTickEvents;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.util.ProblemReporter;
import net.minecraft.world.Difficulty;
import net.minecraft.world.entity.EntitySpawnReason;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.storage.TagValueInput;
import net.minecraft.world.level.storage.TagValueOutput;
import net.minecraft.world.phys.Vec3;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

/** Runs every Colossus attack against a dummy on a dedicated server and checks the results. */
public class BossTest implements ModInitializer {
	private static final Logger LOG = LoggerFactory.getLogger("boss-test");
	private static final Path RESULT = Path.of("boss-test-result.txt");
	private static final int FLOOR = 199;

	private interface Step {
		boolean tick(int t);
	}

	private final Deque<Step> steps = new ArrayDeque<>();
	private final List<String> report = new ArrayList<>();
	private int failures;
	private int stepTick;
	private boolean logLitter;
	private double furthest;
	private boolean done;
	private ServerLevel level;
	private Colossus boss;
	private Mob golem;

	@Override
	public void onInitialize() {
		ServerLifecycleEvents.SERVER_STARTED.register(this::start);
		ServerTickEvents.END_SERVER_TICK.register(this::tick);
	}

	private void note(String line) {
		this.report.add(line);
		LOG.info("[boss-test] {}", line);
	}

	private void check(boolean ok, String what) {
		if (!ok) this.failures++;
		this.note((ok ? "  ok   " : "  FAIL ") + what);
	}

	// ---------------------------------------------------------------- reflection
	private static Object get(Class<?> owner, Object target, String name) {
		try {
			Field f = owner.getDeclaredField(name);
			f.setAccessible(true);
			return f.get(target);
		} catch (ReflectiveOperationException e) {
			throw new AssertionError(e);
		}
	}

	private static void set(Class<?> owner, Object target, String name, Object value) {
		try {
			Field f = owner.getDeclaredField(name);
			f.setAccessible(true);
			f.set(target, value);
		} catch (ReflectiveOperationException e) {
			throw new AssertionError(e);
		}
	}

	private static Class<?> attackClass() {
		return Arrays.stream(Colossus.class.getDeclaredClasses()).filter(c -> c.getSimpleName().equals("Attack")).findFirst().orElseThrow();
	}

	private String attack() {
		return get(Colossus.class, this.boss, "attack").toString();
	}

	private void force(String name) {
		try {
			Method m = Colossus.class.getDeclaredMethod("startAttack", ServerLevel.class, attackClass());
			m.setAccessible(true);
			Object value = Arrays.stream(attackClass().getEnumConstants()).filter(c -> c.toString().equals(name)).findFirst().orElseThrow();
			m.invoke(this.boss, this.level, value);
		} catch (ReflectiveOperationException e) {
			throw new AssertionError(e);
		}
	}

	private List<?> pylons(Colossus of) {
		return (List<?>) get(Colossus.class, of, "pylons");
	}

	private int stagger() {
		return (Integer) get(RebornBoss.class, this.boss, "staggerTicks");
	}

	private void holdRandomAttacks() {
		set(Colossus.class, this.boss, "globalCooldown", 1_000_000);
	}

	// ---------------------------------------------------------------- world
	private void start(MinecraftServer server) {
		this.level = server.overworld();
		server.setDifficulty(Difficulty.NORMAL, true);
		for (int x = -3; x <= 3; x++) for (int z = -3; z <= 3; z++) this.level.setChunkForced(x, z, true);
		for (int x = -26; x <= 26; x++) {
			for (int z = -26; z <= 26; z++) {
				this.level.setBlock(new BlockPos(x, FLOOR, z), Blocks.STONE.defaultBlockState(), 2);
				for (int y = 1; y <= 12; y++) this.level.setBlock(new BlockPos(x, FLOOR + y, z), Blocks.AIR.defaultBlockState(), 2);
			}
		}
		this.level.setBlock(new BlockPos(0, FLOOR, 0), Blocks.LODESTONE.defaultBlockState(), 2);
		this.plan();
	}

	/** Amethyst left above the floor that is not part of a standing pillar. */
	private int litter() {
		int count = 0;
		List<?> bases = this.boss == null ? List.of() : this.pylons(this.boss);
		for (BlockPos p : BlockPos.betweenClosed(-26, FLOOR + 1, -26, 26, FLOOR + 12, 26)) {
			BlockState s = this.level.getBlockState(p);
			boolean amethyst = s.is(Blocks.AMETHYST_BLOCK) || s.is(Blocks.AMETHYST_CLUSTER) || s.is(Blocks.LARGE_AMETHYST_BUD)
					|| s.is(Blocks.MEDIUM_AMETHYST_BUD) || s.is(Blocks.SMALL_AMETHYST_BUD) || s.is(Blocks.BUDDING_AMETHYST) || s.is(Blocks.BARRIER);
			if (!amethyst) continue;
			if (bases.contains(p.immutable()) || bases.contains(p.below()) || bases.contains(p.below(2))) continue;
			if (Arrays.stream(Direction.values()).anyMatch(d -> bases.contains(p.relative(d).below()))) continue;
			count++;
			if (this.logLitter) LOG.info("[boss-test] leftover {} at {} pillars {}", s.getBlock(), p.immutable(), bases);
		}
		return count;
	}

	private int effects() {
		return this.level.getEntitiesOfClass(ColossusFx.class, new net.minecraft.world.phys.AABB(-60, FLOOR - 20, -60, 60, FLOOR + 60, 60)).size();
	}

	private int heaves() {
		return this.level.getEntitiesOfClass(HeaveBlock.class, new net.minecraft.world.phys.AABB(-60, FLOOR - 20, -60, 60, FLOOR + 60, 60)).size();
	}

	private void spawn() {
		this.boss = ModEntities.AMETHYST_COLOSSUS.create(this.level, EntitySpawnReason.COMMAND);
		this.boss.setPos(0.5, FLOOR + 1, 0.5);
		this.boss.setPersistenceRequired();
		this.level.addFreshEntity(this.boss);
		this.golem = (Mob) EntityType.IRON_GOLEM.create(this.level, EntitySpawnReason.COMMAND);
		this.golem.setPos(0.5, FLOOR + 1, 9.5);
		this.golem.removeFreeWill();
		this.golem.getAttribute(Attributes.MAX_HEALTH).setBaseValue(1000);
		this.golem.setHealth(1000);
		this.golem.setPersistenceRequired();
		this.level.addFreshEntity(this.golem);
	}

	private void place(double distance) {
		this.boss.teleportTo(0.5, FLOOR + 1, 0.5);
		this.boss.setDeltaMovement(Vec3.ZERO);
		this.golem.teleportTo(0.5, FLOOR + 1, 0.5 + distance);
		this.golem.setDeltaMovement(Vec3.ZERO);
		this.golem.setHealth(1000);
		this.golem.removeAllEffects();
		this.golem.clearFire();
		this.boss.setTarget(this.golem);
		set(RebornBoss.class, this.boss, "staggerTicks", 0);
		set(RebornBoss.class, this.boss, "recentDamage", 0f);
		this.holdRandomAttacks();
	}

	// ---------------------------------------------------------------- steps
	private void wait(int ticks) {
		this.steps.add(t -> t >= ticks);
	}

	private void run(Runnable r) {
		this.steps.add(t -> {
			r.run();
			return true;
		});
	}

	private void attackCase(String name, double distance, boolean mustHit) {
		float[] hurt = {0};
		double[] far = {0, 0};   // boss travel, boss height
		int[] crystals = {0};
		int[] peak = {0, 0};
		this.run(() -> this.place(distance));
		this.wait(25);
		this.run(() -> {
			this.place(distance);
			this.force(name);
		});
		this.steps.add(t -> {
			this.holdRandomAttacks();
			this.boss.setTarget(this.golem);
			hurt[0] = Math.max(hurt[0], 1000 - this.golem.getHealth());
			far[0] = Math.max(far[0], this.boss.position().subtract(0.5, FLOOR + 1, 0.5).horizontalDistance());
			far[1] = Math.max(far[1], this.boss.getY() - (FLOOR + 1));
			if (t % 5 == 0) crystals[0] = Math.max(crystals[0], this.litter());
			peak[0] = Math.max(peak[0], this.effects());
			peak[1] = Math.max(peak[1], this.heaves());
			if (this.attack().equals("NONE") || t > 220) {
				this.note(String.format("%s (phase %d, %.1f m): %d ticks, dummy lost %.1f, boss moved %.1f, rose %.1f, walls up to %d, effects up to %d, heaving blocks up to %d",
						name, this.boss.phase(), distance, t, hurt[0], far[0], far[1], crystals[0], peak[0], peak[1]));
				this.check(t <= 220, name + " finishes");
				return true;
			}
			return false;
		});
		// late effects (waves, meteors, spikes), then everything must be gone
		this.steps.add(t -> {
			this.holdRandomAttacks();
			hurt[0] = Math.max(hurt[0], 1000 - this.golem.getHealth());
			peak[0] = Math.max(peak[0], this.effects());
			peak[1] = Math.max(peak[1], this.heaves());
			if (t < 130) return false;
			this.check(this.effects() == 0 && this.heaves() == 0, name + " effects are all gone (" + this.effects() + " effects, " + this.heaves() + " heaving blocks)");
			this.check(peak[0] < 220 && peak[1] < 400, name + " stays within effect budget (" + peak[0] + " effects, " + peak[1] + " heaving blocks)");
			if (mustHit) this.check(hurt[0] > 0, name + " can hit a standing target (lost " + hurt[0] + ")");
			this.logLitter = true;
			this.check(this.litter() == 0, name + " leaves no crystals behind (" + this.litter() + ")");
			this.logLitter = false;
			return true;
		});
	}

	private void plan() {
		this.wait(60);
		this.run(this::spawn);
		this.wait(40);
		this.note("=== awakening");
		this.attackCase("INTRO", 9, false);
		this.note("=== phase 0");
		for (String a : new String[] {"SWEEP", "STOMP"}) this.attackCase(a, 3.5, true);
		for (String a : new String[] {"BARRAGE", "FAN", "WAVE", "BEAM", "BLINK", "LEAP", "METEOR", "VORTEX", "PRISON", "BOULDER", "FOREST"}) this.attackCase(a, 9, true);
		this.attackCase("LEAP", 17, true);
		this.attackCase("BOULDER", 17, true);

		// phase 1: pillars
		this.run(() -> {
			this.note("=== phase 1");
			this.place(12);
			this.boss.setHealth(this.boss.getMaxHealth() * 0.45f);
		});
		this.steps.add(t -> {
			this.holdRandomAttacks();
			if (t < 10 || !this.attack().equals("NONE")) return t > 300;
			this.check(this.boss.phase() == 1, "half health starts phase 1");
			this.check(this.pylons(this.boss).size() == 4, "roar raises four pillars (" + this.pylons(this.boss).size() + ")");
			return true;
		});
		this.wait(60);
		for (String a : new String[] {"SWEEP", "STOMP"}) this.attackCase(a, 3.5, true);
		for (String a : new String[] {"BARRAGE", "FAN", "WAVE", "BEAM", "SPIN", "CHARGE", "BLINK", "LEAP", "METEOR", "VORTEX", "PRISON", "BOULDER", "FOREST"}) this.attackCase(a, 9, true);

		// charging into a wall stuns
		boolean[] stunned = {false};
		this.run(() -> {
			for (int x = -4; x <= 4; x++) for (int y = 1; y <= 6; y++) this.level.setBlock(new BlockPos(x, FLOOR + y, 13), Blocks.OBSIDIAN.defaultBlockState(), 2);
			this.place(8);
			this.force("CHARGE");
		});
		this.steps.add(t -> {
			this.holdRandomAttacks();
			stunned[0] |= this.stagger() > 0;
			if (t < 100) return false;
			this.check(stunned[0], "charging into a wall stuns the boss");
			for (int x = -4; x <= 4; x++) for (int y = 1; y <= 6; y++) this.level.setBlock(new BlockPos(x, FLOOR + y, 13), Blocks.AIR.defaultBlockState(), 2);
			return true;
		});

		// saving and loading
		this.run(() -> {
			TagValueOutput out = TagValueOutput.createWithContext(ProblemReporter.DISCARDING, this.level.registryAccess());
			this.boss.saveWithoutId(out);
			CompoundTag tag = out.buildResult();
			Colossus copy = ModEntities.AMETHYST_COLOSSUS.create(this.level, EntitySpawnReason.LOAD);
			copy.load(TagValueInput.create(ProblemReporter.DISCARDING, this.level.registryAccess(), tag));
			this.check(copy.phase() == 1, "phase survives save and load");
			this.check(this.pylons(copy).size() == 4, "pillars survive save and load");
		});
		this.run(() -> {
			for (Object o : new ArrayList<>(this.pylons(this.boss))) {
				BlockPos base = (BlockPos) o;
				for (int y = 2; y >= 0; y--) this.level.setBlock(base.above(y), Blocks.AIR.defaultBlockState(), 3);
			}
		});
		this.wait(10);
		this.run(() -> this.check(this.pylons(this.boss).isEmpty(), "mining the pillars breaks the shield"));

		// phase 2
		this.run(() -> {
			this.note("=== phase 2");
			this.place(12);
			this.boss.setHealth(this.boss.getMaxHealth() * 0.2f);
		});
		this.steps.add(t -> {
			this.holdRandomAttacks();
			if (t < 10 || !this.attack().equals("NONE")) return t > 300;
			this.check(this.boss.phase() == 2, "quarter health starts the frenzy");
			return true;
		});
		this.wait(130);
		for (String a : new String[] {"SWEEP", "STOMP", "SHATTER"}) this.attackCase(a, 3.5, true);
		for (String a : new String[] {"BARRAGE", "FAN", "WAVE", "BEAM", "SPIN", "CHARGE", "LEAP", "METEOR", "VORTEX", "BOULDER", "FOREST"}) this.attackCase(a, 9, true);

		// free fight: the boss picks attacks itself
		Map<String, Integer> used = new TreeMap<>();
		String[] previous = {"NONE"};
		this.run(() -> {
			this.note("=== free fight");
			this.place(9);
		});
		this.steps.add(t -> {
			if (t == 0) set(Colossus.class, this.boss, "globalCooldown", 5);
			double[] distances = {3.5, 9, 18, 6, 12};
			if (t % 400 == 399) {
				this.golem.teleportTo(0.5, FLOOR + 1, 0.5 + distances[(t / 400 + 1) % distances.length]);
				this.golem.setHealth(1000);
			}
			this.boss.setTarget(this.golem);
			if (this.golem.getHealth() < 500) this.golem.setHealth(1000);
			if (this.golem.getY() < FLOOR || this.golem.position().horizontalDistance() > 24) this.golem.teleportTo(0.5, FLOOR + 1, 9.5);
			this.furthest = Math.max(this.furthest, this.boss.position().subtract(0.5, 0, 0.5).horizontalDistance());
			String now = this.attack();
			if (!now.equals(previous[0])) {
				if (!now.equals("NONE")) used.merge(now, 1, Integer::sum);
				previous[0] = now;
			}
			if (t < 4000) return false;
			this.note("attacks used: " + used + "; furthest from centre " + this.furthest);
			this.check(used.size() >= 10, "the boss uses a wide mix of attacks (" + used.size() + ")");
			this.check(this.boss.isAlive() && this.boss.position().horizontalDistance() < 30 && this.boss.getY() > FLOOR,
					"the boss is still in the arena at " + this.boss.position());
			return true;
		});

		// death in the middle of an attack
		this.run(() -> {
			this.note("=== death");
			this.place(9);
			this.force("WAVE");
		});
		this.wait(50);
		this.run(() -> {
			this.note("amethyst blocks before death: " + this.litter());
			set(RebornBoss.class, this.boss, "invulnerableTicks", 0);
			this.boss.hurtServer(this.level, this.level.damageSources().genericKill(), 1_000_000f);
			this.check(this.boss.isDeadOrDying(), "the boss dies");
		});
		this.wait(160);
		this.run(() -> {
			this.check(this.boss.isRemoved(), "the corpse is removed after the death animation");
			this.check(this.litter() == 0, "nothing left in the arena (" + this.litter() + ")");
			this.check(this.effects() == 0 && this.heaves() == 0, "no effects left after death (" + this.effects() + ", " + this.heaves() + ")");
		});
	}

	private void tick(MinecraftServer server) {
		if (this.done || this.level == null) return;
		try {
			if (this.golem != null && this.stepTick % 100 == 0) this.golem.invulnerableTime = 0;
			Step step = this.steps.peek();
			if (step == null) {
				this.finish(server);
				return;
			}
			if (step.tick(this.stepTick++)) {
				this.steps.poll();
				this.stepTick = 0;
			}
		} catch (Throwable e) {
			LOG.error("[boss-test] exception", e);
			this.check(false, "exception: " + e);
			this.finish(server);
		}
	}

	private void finish(MinecraftServer server) {
		this.done = true;
		List<String> out = new ArrayList<>();
		out.add(this.failures == 0 ? "PASS" : "FAIL (" + this.failures + ")");
		out.addAll(this.report);
		try {
			Files.write(RESULT, out, StandardCharsets.UTF_8);
		} catch (IOException e) {
			LOG.error("[boss-test] cannot write result", e);
		}
		server.halt(false);
	}
}
