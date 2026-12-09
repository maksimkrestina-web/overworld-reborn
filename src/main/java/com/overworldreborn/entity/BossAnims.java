package com.overworldreborn.entity;

import java.util.Map;

import net.minecraft.util.Mth;
import net.minecraft.world.entity.LivingEntity;
import software.bernie.geckolib.animatable.GeoEntity;
import software.bernie.geckolib.animatable.manager.AnimatableManager;
import software.bernie.geckolib.animation.AnimationController;
import software.bernie.geckolib.animation.RawAnimation;
import software.bernie.geckolib.animation.object.PlayState;

/** Controllers for the hand-made boss models (animation.<name>.idle / walk / run / attacks / hurt / death / orbit_idle). */
public final class BossAnims {
	private BossAnims() {
	}

	public static String a(String model, String anim) {
		return "animation." + model + "." + anim;
	}

	/** triggers: our trigger key (attack, cast, slam, roar, leap, ...) -> the model's animation name. */
	public static <T extends LivingEntity & GeoEntity> void register(T e, AnimatableManager.ControllerRegistrar c, String model,
			Map<String, String> triggers, boolean orbit) {
		RawAnimation idle = RawAnimation.begin().thenLoop(a(model, "idle"));
		RawAnimation walk = RawAnimation.begin().thenLoop(a(model, "walk"));
		RawAnimation run = RawAnimation.begin().thenLoop(a(model, "run"));
		RawAnimation death = RawAnimation.begin().thenPlayAndHold(a(model, "death"));
		c.add(new AnimationController<T>("main", 5, test -> {
			if (e.isDeadOrDying()) return test.setAndContinue(death);
			double dx = e.getX() - e.xo, dz = e.getZ() - e.zo;
			double v = Math.sqrt(dx * dx + dz * dz);
			if (v > 0.2) {
				test.setControllerSpeed((float) Mth.clamp(v / 0.3, 0.8, 1.6));
				return test.setAndContinue(run);
			}
			if (v > 0.01) {
				test.setControllerSpeed((float) Mth.clamp(v / 0.1, 0.7, 1.6));
				return test.setAndContinue(walk);
			}
			test.setControllerSpeed(1.0f);
			return test.setAndContinue(idle);
		}));
		AnimationController<T> action = new AnimationController<>("action", 4, test -> PlayState.STOP);
		for (Map.Entry<String, String> t : triggers.entrySet()) {
			action.triggerableAnim(t.getKey(), RawAnimation.begin().thenPlay(a(model, t.getValue())));
		}
		c.add(action);
		if (orbit) {
			RawAnimation o = RawAnimation.begin().thenLoop(a(model, "orbit_idle"));
			c.add(new AnimationController<T>("orbit", 10, test -> e.isDeadOrDying() ? PlayState.STOP : test.setAndContinue(o)));
		}
		c.add(new AnimationController<T>("hurt", 0, test -> PlayState.STOP)
				.triggerableAnim("hurt", RawAnimation.begin().thenPlay(a(model, "hurt"))));
	}
}
