package com.overworldreborn.gametest;

import java.lang.reflect.Field;
import java.lang.reflect.Method;
import java.util.Arrays;

import com.overworldreborn.entity.Colossus;
import com.overworldreborn.registry.ModEntities;
import net.fabricmc.fabric.api.client.gametest.v1.FabricClientGameTest;
import net.fabricmc.fabric.api.client.gametest.v1.context.ClientGameTestContext;
import net.fabricmc.fabric.api.client.gametest.v1.context.TestSingleplayerContext;
import net.minecraft.core.BlockPos;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.EntitySpawnReason;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.level.block.Blocks;

/** Poses the Colossus for a few screenshots: walking after an attack, the beam, the new attacks. */
@SuppressWarnings("UnstableApiUsage")
public class ShotTest implements FabricClientGameTest {
	private static final int FLOOR = 199;
	private Colossus boss;
	private Mob golem;

	@Override
	public void runTest(ClientGameTestContext context) {
		try (TestSingleplayerContext world = context.worldBuilder().create()) {
			world.getClientWorld().waitForChunksRender();
			world.getServer().runCommand("time set 6000");
			world.getServer().runCommand("weather clear");
			world.getServer().runCommand("difficulty normal");
			world.getServer().runCommand("gamemode spectator @a");
			world.getServer().runCommand("tp @a 0 210 0");
			context.waitTicks(20);
			world.getServer().runOnServer(this::arena);
			context.runOnClient(mc -> mc.options.hideGui = true);

			// legs: attack first, then walk; close side views a few ticks apart
			this.camera(context, world, 8, 2.5, 4, 90, 4);
			world.getServer().runOnServer(s -> this.place(22));
			this.holding(context, world, 20);
			world.getServer().runOnServer(s -> this.force(s, "SWEEP"));
			this.holding(context, world, 40);
			for (int i = 0; i < 4; i++) {
				context.takeScreenshot("02_walk_after_attack_" + i);
				this.holding(context, world, 7);
			}

			this.shoot(context, world, "BEAM", 14, 75, "03_beam_side", 9, 3, 3, 90, 4);
			this.shoot(context, world, "BEAM", 14, 75, "04_beam_front", 3, 3.5, 7, 157, 6);
			this.shoot(context, world, "SPIN", 14, 70, "05_spin", 0, 16, -12, 0, 48);
			this.shoot(context, world, "LEAP", 12, 29, "06_leap", 18, 5, 6, 90, 6);
			this.shoot(context, world, "METEOR", 10, 36, "07_starfall", 14, 9, -4, 58, 24);
			this.shoot(context, world, "PRISON", 10, 38, "08_cage", 9, 6, 2, 50, 28);
			this.shoot(context, world, "VORTEX", 9, 44, "09_vortex", 10, 5, 8, 128, 14);
			this.shoot(context, world, "WAVE", 12, 52, "10_spikes", 12, 8, -2, 58, 24);
		}
	}

	/** Waits without letting the boss start an attack of its own. */
	private void holding(ClientGameTestContext context, TestSingleplayerContext world, int ticks) {
		for (int i = 0; i < ticks; i++) {
			world.getServer().runOnServer(s -> this.hold());
			context.waitTicks(1);
		}
	}

	private void shoot(ClientGameTestContext context, TestSingleplayerContext world, String attack, double distance, int ticks, String name,
			double x, double y, double z, float yaw, float pitch) {
		world.getServer().runOnServer(s -> this.place(distance));
		this.camera(context, world, x, y, z, yaw, pitch);
		this.holding(context, world, 130);
		world.getServer().runOnServer(s -> {
			this.place(distance);
			this.force(s, attack);
		});
		this.holding(context, world, ticks);
		context.takeScreenshot(name);
	}

	/** Camera position relative to the arena floor; yaw 0 looks toward +z, 90 toward -x. */
	private void camera(ClientGameTestContext context, TestSingleplayerContext world, double x, double y, double z, float yaw, float pitch) {
		world.getServer().runCommand("tp @a " + (x + 0.5) + " " + (FLOOR + 1 + y - 1.62) + " " + (z + 0.5) + " " + yaw + " " + pitch);
		context.waitTicks(10);
	}

	private void arena(MinecraftServer server) {
		ServerLevel level = server.overworld();
		for (int x = -24; x <= 24; x++) {
			for (int z = -24; z <= 24; z++) level.setBlock(new BlockPos(x, FLOOR, z), Blocks.SMOOTH_STONE.defaultBlockState(), 2);
		}
		level.setBlock(new BlockPos(0, FLOOR, 0), Blocks.LODESTONE.defaultBlockState(), 2);
		this.boss = ModEntities.AMETHYST_COLOSSUS.create(level, EntitySpawnReason.COMMAND);
		this.boss.setPos(0.5, FLOOR + 1, 0.5);
		this.boss.setPersistenceRequired();
		level.addFreshEntity(this.boss);
		this.golem = (Mob) EntityType.IRON_GOLEM.create(level, EntitySpawnReason.COMMAND);
		this.golem.setPos(0.5, FLOOR + 1, 14.5);
		this.golem.removeFreeWill();
		this.golem.getAttribute(Attributes.MAX_HEALTH).setBaseValue(1000);
		this.golem.setHealth(1000);
		this.golem.setPersistenceRequired();
		level.addFreshEntity(this.golem);
		this.hold();
	}

	private void place(double distance) {
		this.boss.teleportTo(0.5, FLOOR + 1, 0.5);
		this.golem.teleportTo(0.5, FLOOR + 1, 0.5 + distance);
		this.golem.setHealth(1000);
		this.boss.setTarget(this.golem);
		this.boss.setYRot(0);
		this.boss.setYBodyRot(0);
		this.boss.setYHeadRot(0);
		this.hold();
	}

	private void hold() {
		try {
			Field f = Colossus.class.getDeclaredField("globalCooldown");
			f.setAccessible(true);
			f.set(this.boss, 1_000_000);
		} catch (ReflectiveOperationException e) {
			throw new AssertionError(e);
		}
	}

	private void force(MinecraftServer server, String name) {
		try {
			Class<?> attack = Arrays.stream(Colossus.class.getDeclaredClasses()).filter(c -> c.getSimpleName().equals("Attack")).findFirst().orElseThrow();
			Method m = Colossus.class.getDeclaredMethod("startAttack", ServerLevel.class, attack);
			m.setAccessible(true);
			m.invoke(this.boss, server.overworld(), Arrays.stream(attack.getEnumConstants()).filter(c -> c.toString().equals(name)).findFirst().orElseThrow());
		} catch (ReflectiveOperationException e) {
			throw new AssertionError(e);
		}
	}
}
