package com.overworldreborn.gametest;

import java.lang.reflect.Field;
import java.lang.reflect.Method;
import java.util.Arrays;

import com.overworldreborn.entity.Colossus;
import com.overworldreborn.registry.ModEntities;
import net.fabricmc.fabric.api.client.gametest.v1.FabricClientGameTest;
import net.fabricmc.fabric.api.client.gametest.v1.context.ClientGameTestContext;
import net.fabricmc.fabric.api.client.gametest.v1.context.TestSingleplayerContext;
import net.fabricmc.fabric.api.client.gametest.v1.screenshot.TestScreenshotOptions;
import net.minecraft.core.BlockPos;
import net.minecraft.resources.Identifier;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.EntitySpawnReason;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.levelgen.structure.templatesystem.StructurePlaceSettings;
import net.minecraft.world.level.levelgen.structure.templatesystem.StructureTemplate;

/**
 * Promo shots for the mod page: the real Colossus arena (crystal.nbt), the boss and a knight dummy, a hand-aimed camera,
 * no HUD, 1920x1080. Coordinates are relative to the arena centre: x forward (the dummy stands on +x), z sideways, y above the floor.
 */
@SuppressWarnings("UnstableApiUsage")
public class ShotTest implements FabricClientGameTest {
	private static final int FLOOR = 200;           // top of the arena floor
	private static final int DUSK = 12400, NIGHT = 13700;
	private Colossus boss;
	private Mob dummy;

	/** One frame: attack to force (null: none), dummy distance, ticks after the start, camera, look-at, fov, time of day. */
	private record Shot(String name, String attack, double dist, int ticks, double[] cam, double[] look, int fov, int time) {}

	private static double[] v(double x, double y, double z) {
		return new double[] {x, y, z};
	}

	private static Shot s(String name, String attack, double dist, int ticks, double[] cam, double[] look, int fov, int time) {
		return new Shot(name, attack, dist, ticks, cam, look, fov, time);
	}

	@Override
	public void runTest(ClientGameTestContext context) {
		try (TestSingleplayerContext world = context.worldBuilder().create()) {
			world.getClientWorld().waitForChunksRender();
			world.getServer().runCommand("weather clear");
			world.getServer().runCommand("difficulty normal");
			world.getServer().runCommand("gamemode spectator @a");
			world.getServer().runCommand("tp @a 0 215 0");
			context.waitTicks(20);
			world.getServer().runOnServer(this::arena);
			context.waitTicks(40);
			world.getClientWorld().waitForChunksRender();
			context.runOnClient(mc -> {
				mc.options.hideGui = true;
				mc.options.gamma().set(0.8);
			});

			this.shoot(context, world, s("00_icon_a", null, 12, 30, v(3.6, 4.0, 0.6), v(0, 3.9, 0), 42, NIGHT));
			this.shoot(context, world, s("00_icon_b", null, 12, 30, v(3.0, 3.3, 2.3), v(0, 3.9, 0), 42, NIGHT));
			this.shoot(context, world, s("00_icon_c", "INTRO", 12, 97, v(3.8, 4.4, 0.6), v(0, 4.4, 0), 45, DUSK));
			this.shoot(context, world, s("01_arena_overview", null, 12, 60, v(10, 8, 8.4), v(0, 2.5, 0), 65, DUSK));
			this.shoot(context, world, s("02_awakening", "INTRO", 12, 40, v(6, 1.2, -6.5), v(0, 2.2, 0), 65, DUSK));
			this.shoot(context, world, s("03_awakening_roar", "INTRO", 12, 97, v(6, 3.4, 2.2), v(0, 3.8, 0), 60, DUSK));
			this.shoot(context, world, s("04_stomp", "STOMP", 6, 30, v(8, 1.5, -7), v(0, 1.5, 0), 62, NIGHT));
			this.shoot(context, world, s("05_fissure", "WAVE", 12, 40, v(-1, 2.5, -9), v(6, 1.5, 0), 62, NIGHT));
			this.shoot(context, world, s("06_beam", "BEAM", 14, 76, v(3, 2.2, -10.5), v(2, 3.5, 0), 62, NIGHT));
			this.shoot(context, world, s("07_leap", "LEAP", 12, 28, v(-1.7, 2.5, -9.8), v(5, 5, 0), 60, DUSK));
			this.shoot(context, world, s("08_leap_slam", "LEAP", 12, 41, v(5, 2.5, -8.7), v(11, 1.5, 0), 60, DUSK));
			this.shoot(context, world, s("09_starfall", "METEOR", 10, 42, v(-3, 1.8, -8), v(8, 7, 0), 62, NIGHT));
			this.shoot(context, world, s("10_vortex", "VORTEX", 9, 66, v(4, 2.2, -9.5), v(1, 2.2, 0), 60, NIGHT));
			this.shoot(context, world, s("11_cage", "PRISON", 10, 50, v(3, 2.5, -9), v(10, 2.5, 0), 55, NIGHT));
			this.shoot(context, world, s("12_boulder_lift", "BOULDER", 13, 34, v(6, 1.2, -5), v(0, 4.5, 0), 65, DUSK));
			this.shoot(context, world, s("13_boulder_throw", "BOULDER", 13, 52, v(-5, 2, -6), v(6, 5, 0), 62, DUSK));

			this.phaseTwo(context, world);

			this.shoot(context, world, s("16_crystal_forest", "FOREST", 9, 52, v(-11, 15, -3), v(2, 0, 0), 60, NIGHT));
			this.shoot(context, world, s("17_spinning_beam", "SPIN", 14, 82, v(0, 2.2, -10.5), v(0, 3.4, 0), 62, NIGHT));
			this.shoot(context, world, s("18_charge", "CHARGE", 14, 20, v(12, 1.8, 0), v(0, 2.5, 0), 65, DUSK));
			this.shoot(context, world, s("19_shatter", "SHATTER", 4, 80, v(13, 6, 0), v(0, 1.5, 0), 62, NIGHT));

			// the enraged boss dies: only logged
			world.getServer().runOnServer(s -> this.place(9));
			this.holding(context, world, 60);
			world.getServer().runOnServer(s -> this.boss.hurtServer(s.overworld(), s.overworld().damageSources().genericKill(), 1_000_000f));
			for (int i = 0; i <= 130; i += 10) {
				final int n = i;
				world.getServer().runOnServer(s -> System.out.println("@@DEATH +" + n + " removed=" + this.boss.isRemoved() + " dying=" + this.boss.isDeadOrDying()
						+ " deathTime=" + this.boss.deathTime + " hp=" + this.boss.getHealth() + " pos=" + this.boss.position()));
				context.waitTicks(10);
			}

			// a fresh boss for the death scene
			world.getServer().runCommand("time set " + DUSK);
			world.getServer().runOnServer(s -> this.freshBoss(s.overworld()));
			world.getServer().runOnServer(s -> this.place(9));
			context.runOnClient(mc -> mc.options.fov().set(60));
			this.camera(context, world, v(7, 2, -6), v(0, 3, 0), 60);
			this.holding(context, world, 100);
			world.getServer().runOnServer(s -> this.boss.hurtServer(s.overworld(), s.overworld().damageSources().genericKill(), 1_000_000f));
			context.waitTicks(60);
			this.take(context, "20_death_cracking");
			context.waitTicks(52);
			this.take(context, "21_death_shatter");
		}
	}

	/** Half health: the roar, the lightning and the four pillars. */
	private void phaseTwo(ClientGameTestContext context, TestSingleplayerContext world) {
		world.getServer().runCommand("time set " + NIGHT);
		world.getServer().runOnServer(s -> this.place(12));
		context.runOnClient(mc -> mc.options.fov().set(65));
		this.camera(context, world, v(10.5, 2.5, 0), v(0, 3.5, 0), 65);
		this.holding(context, world, 100);
		world.getServer().runOnServer(s -> {
			this.place(12);
			this.boss.setHealth(this.boss.getMaxHealth() * 0.45f);
		});
		this.holding(context, world, 38);
		this.take(context, "14_phase_two_roar");
		context.runOnClient(mc -> mc.options.fov().set(60));
		this.camera(context, world, v(9, 4, -7.5), v(0, 3, 0), 60);
		this.holding(context, world, 80);
		this.take(context, "15_pillars");
	}

	private void take(ClientGameTestContext context, String name) {
		context.takeScreenshot(TestScreenshotOptions.of(name).withSize(1920, 1080));
	}

	/** Waits without letting the boss start an attack of its own. */
	private void holding(ClientGameTestContext context, TestSingleplayerContext world, int ticks) {
		for (int i = 0; i < ticks; i++) {
			world.getServer().runOnServer(s -> this.hold());
			context.waitTicks(1);
		}
	}

	private void shoot(ClientGameTestContext context, TestSingleplayerContext world, Shot shot) {
		world.getServer().runCommand("time set " + shot.time());
		world.getServer().runOnServer(s -> this.place(shot.dist()));
		context.runOnClient(mc -> mc.options.fov().set(shot.fov()));
		this.camera(context, world, shot.cam(), shot.look(), shot.fov());
		this.holding(context, world, 100);
		world.getServer().runOnServer(s -> {
			this.place(shot.dist());
			if (shot.attack() != null) this.force(s, shot.attack());
			else this.boss.setNoAi(true);
		});
		this.holding(context, world, shot.ticks());
		this.take(context, shot.name());
		world.getServer().runOnServer(s -> this.boss.setNoAi(false));
	}

	/** Puts the spectator camera at cam, looking at the given point (both relative to the arena centre). */
	private void camera(ClientGameTestContext context, TestSingleplayerContext world, double[] cam, double[] look, int fov) {
		double dx = look[0] - cam[0], dy = look[1] - cam[1], dz = look[2] - cam[2];
		double yaw = Math.toDegrees(Math.atan2(-dx, dz));
		double pitch = -Math.toDegrees(Math.atan2(dy, Math.hypot(dx, dz)));
		world.getServer().runCommand(String.format(java.util.Locale.ROOT, "tp @a %.3f %.3f %.3f %.2f %.2f",
				cam[0] + 0.5, FLOOR + 1 + cam[1] - 1.62, cam[2] + 0.5, yaw, pitch));
		context.waitTicks(10);
	}

	private void arena(MinecraftServer server) {
		ServerLevel level = server.overworld();
		BlockPos origin = new BlockPos(-34, FLOOR - 8, -34);
		StructureTemplate template = level.getStructureManager().getOrCreate(Identifier.parse("overworld_reborn:boss_arena/crystal"));
		System.out.println("@@ARENA size " + template.getSize());
		template.placeInWorld(level, origin, origin, new StructurePlaceSettings(), level.getRandom(), 2);
		level.setBlock(new BlockPos(0, FLOOR + 1, 0), Blocks.AIR.defaultBlockState(), 2);   // the lodestone altar
		this.boss = ModEntities.AMETHYST_COLOSSUS.create(level, EntitySpawnReason.COMMAND);
		this.boss.setPos(0.5, FLOOR + 1, 0.5);
		this.boss.setPersistenceRequired();
		level.addFreshEntity(this.boss);
		this.dummy = (Mob) EntityType.HUSK.create(level, EntitySpawnReason.COMMAND);
		this.dummy.setPos(12.5, FLOOR + 1, 0.5);
		this.dummy.removeFreeWill();
		this.dummy.getAttribute(Attributes.MAX_HEALTH).setBaseValue(1000);
		this.dummy.setHealth(1000);
		this.dummy.setPersistenceRequired();
		this.dummy.setItemSlot(EquipmentSlot.HEAD, new ItemStack(Items.NETHERITE_HELMET));
		this.dummy.setItemSlot(EquipmentSlot.CHEST, new ItemStack(Items.NETHERITE_CHESTPLATE));
		this.dummy.setItemSlot(EquipmentSlot.LEGS, new ItemStack(Items.NETHERITE_LEGGINGS));
		this.dummy.setItemSlot(EquipmentSlot.FEET, new ItemStack(Items.NETHERITE_BOOTS));
		this.dummy.setItemSlot(EquipmentSlot.MAINHAND, new ItemStack(Items.DIAMOND_SWORD));
		level.addFreshEntity(this.dummy);
		this.hold();
	}

	private void freshBoss(ServerLevel level) {
		this.boss.discard();
		this.boss = ModEntities.AMETHYST_COLOSSUS.create(level, EntitySpawnReason.COMMAND);
		this.boss.setPos(0.5, FLOOR + 1, 0.5);
		this.boss.setPersistenceRequired();
		level.addFreshEntity(this.boss);
		this.hold();
	}

	private void place(double distance) {
		this.boss.teleportTo(0.5, FLOOR + 1, 0.5);
		this.dummy.teleportTo(0.5 + distance, FLOOR + 1, 0.5);
		this.dummy.setHealth(1000);
		this.dummy.setYRot(90);
		this.dummy.setYBodyRot(90);
		this.dummy.setYHeadRot(90);
		this.boss.setTarget(this.dummy);
		this.boss.setYRot(-90);
		this.boss.setYBodyRot(-90);
		this.boss.setYHeadRot(-90);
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
