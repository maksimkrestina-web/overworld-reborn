package com.overworldreborn.entity;

import java.util.Map;

import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.LivingEntity;
import software.bernie.geckolib.animatable.GeoEntity;
import software.bernie.geckolib.animatable.manager.AnimatableManager;
import software.bernie.geckolib.animation.AnimationController;
import software.bernie.geckolib.animation.RawAnimation;
import software.bernie.geckolib.animation.object.PlayState;

/** Shared GeckoLib controllers for every regular mob, driven by the hand-made models (animation.<model>.<name>).
 * Controllers: main = idle/walk/run by speed (death holds), action = triggered attacks, hurt = flinch. */
public final class MobAnims {
	/** How long a dying mob stays on screen so its death animation can play out. */
	public static final int DEATH_TICKS = 60;

	/** Our trigger key (attack, cast, slam, leap, roar) -> the model's animation name. */
	private static final Map<String, Map<String, String>> TRIGGERS = Map.ofEntries(
			Map.entry("crystal_crawler", Map.of("attack", "attack_bite", "cast", "resonate", "slam", "attack_bite", "leap", "attack_bite", "roar", "resonate")),
			Map.entry("forest_goblin", Map.of("attack", "attack_stab", "cast", "throw_rock", "slam", "attack_leap", "leap", "attack_leap", "roar", "taunt")),
			Map.entry("magma_salamander", Map.of("attack", "attack_bite", "cast", "spit_fire", "slam", "tail_whip", "leap", "attack_bite", "roar", "tail_whip")),
			Map.entry("snow_troll", Map.of("attack", "attack_swipe", "cast", "throw_ice", "slam", "attack_smash", "leap", "attack_smash", "roar", "roar")),
			Map.entry("desert_scorpion", Map.of("attack", "attack_sting", "cast", "threat", "slam", "attack_pinch", "leap", "attack_sting", "roar", "threat")),
			Map.entry("bog_lurker", Map.of("attack", "attack_claw", "cast", "spit_mud", "slam", "attack_grab", "leap", "attack_bite", "roar", "emerge")),
			Map.entry("scarecrow", Map.of("attack", "attack_reap", "cast", "throw_scythe", "slam", "attack_chop", "leap", "attack_spin", "roar", "awaken")),
			Map.entry("jade_mantis", Map.of("attack", "attack_slash", "cast", "wing_display", "slam", "attack_slash", "leap", "attack_slash", "roar", "wing_display")),
			Map.entry("beastfolk_warrior", Map.of("attack", "attack_slash", "cast", "attack_combo", "slam", "attack_thrust", "leap", "attack_thrust", "roar", "alert")),
			Map.entry("beastfolk", Map.of("attack", "greet", "cast", "trade_offer", "slam", "refuse", "leap", "accept", "roar", "panic")),
			Map.entry("beastfolk_child", Map.of("attack", "wave", "cast", "greet", "slam", "cower", "leap", "jump", "roar", "nod")),
			Map.entry("forest_deer", Map.of("attack", "attack_butt", "cast", "alert", "slam", "attack_butt", "leap", "attack_butt", "roar", "alert")),
			Map.entry("sand_fennec", Map.of("attack", "pounce", "cast", "alert", "slam", "pounce", "leap", "pounce", "roar", "alert")),
			Map.entry("jade_red_panda", Map.of("attack", "attack_swipe", "cast", "stand_sniff", "slam", "attack_swipe", "leap", "attack_swipe", "roar", "stand_sniff")),
			Map.entry("ash_boar", Map.of("attack", "attack_gore", "cast", "alert", "slam", "attack_gore", "leap", "attack_gore", "roar", "alert")),
			Map.entry("snow_hare", Map.of("attack", "thump", "cast", "frost_pulse", "slam", "thump", "leap", "thump", "roar", "thump")),
			Map.entry("bog_capybara", Map.of("attack", "attack_bite", "cast", "yawn", "slam", "attack_bite", "leap", "attack_bite", "roar", "yawn")),
			Map.entry("crystal_beetle", Map.of("attack", "attack_ram", "cast", "crystal_burst", "slam", "attack_bite", "leap", "attack_ram", "roar", "crystal_burst")));

	private MobAnims() {
	}

	/** Beastfolk come in two sexes (a fixed look per individual, from the UUID): model name for an entity id. */
	public static String modelFor(String id, int variant) {
		String sex = variant % 2 == 0 ? "male" : "female";
		return switch (id) {
			case "beastfolk" -> "beastfolk_merchant_" + sex;
			case "beastfolk_warrior" -> "beastfolk_warrior_" + sex;
			case "beastfolk_child" -> "beastfolk_child_" + sex;
			default -> id;
		};
	}

	public static int variantOf(LivingEntity e) {
		return Math.floorMod(e.getUUID().hashCode(), 2);
	}

	public static String modelOf(LivingEntity e) {
		String id = BuiltInRegistries.ENTITY_TYPE.getKey(e.getType()).getPath();
		return modelFor(id, variantOf(e));
	}

	private static String a(String model, String anim) {
		return "animation." + model + "." + anim;
	}

	/** A dying mob lingers for DEATH_TICKS (instead of the vanilla 20) so the death animation can finish. */
	public static void tickDeath(LivingEntity e) {
		++e.deathTime;
		if (e.deathTime >= DEATH_TICKS && !e.level().isClientSide() && !e.isRemoved()) {
			e.level().broadcastEntityEvent(e, (byte) 60);
			e.remove(net.minecraft.world.entity.Entity.RemovalReason.KILLED);
		}
	}

	public static <T extends LivingEntity & GeoEntity> void register(T e, AnimatableManager.ControllerRegistrar controllers) {
		String id = BuiltInRegistries.ENTITY_TYPE.getKey(e.getType()).getPath();
		String m = modelOf(e);
		Map<String, String> triggers = TRIGGERS.getOrDefault(id, Map.of());
		RawAnimation idle = RawAnimation.begin().thenLoop(a(m, "idle"));
		RawAnimation walk = RawAnimation.begin().thenLoop(a(m, "walk"));
		RawAnimation run = RawAnimation.begin().thenLoop(a(m, "run"));
		RawAnimation death = RawAnimation.begin().thenPlayAndHold(a(m, "death"));
		AnimationController<T> action = new AnimationController<>("action", 3, test -> PlayState.STOP);
		for (Map.Entry<String, String> t : triggers.entrySet()) {
			action.triggerableAnim(t.getKey(), RawAnimation.begin().thenPlay(a(m, t.getValue())));
		}
		controllers.add(
				new AnimationController<T>("main", 4, test -> {
					if (e.isDeadOrDying()) return test.setAndContinue(death);
					double dx = e.getX() - e.xo, dz = e.getZ() - e.zo;
					double v = Math.sqrt(dx * dx + dz * dz);
					if (v > 0.16) {
						test.setControllerSpeed((float) Mth.clamp(v / 0.22, 0.8, 1.5));
						return test.setAndContinue(run);
					}
					if (v > 0.008) {
						test.setControllerSpeed((float) Mth.clamp(v / 0.07, 0.7, 1.8));
						return test.setAndContinue(walk);
					}
					test.setControllerSpeed(1.0f);
					return test.setAndContinue(idle);
				}),
				action,
				new AnimationController<T>("hurt", 0, test -> PlayState.STOP)
						.triggerableAnim("hurt", RawAnimation.begin().thenPlay(a(m, "hurt"))));
	}
}
