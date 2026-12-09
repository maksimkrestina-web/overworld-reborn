package com.overworldreborn.entity;

import net.minecraft.util.Mth;
import net.minecraft.world.entity.LivingEntity;
import software.bernie.geckolib.animatable.GeoEntity;
import software.bernie.geckolib.animatable.manager.AnimatableManager;
import software.bernie.geckolib.animation.AnimationController;
import software.bernie.geckolib.animation.RawAnimation;
import software.bernie.geckolib.animation.object.PlayState;

/** Shared GeckoLib controllers for every regular mob: idle/walk (speed-matched), triggered attacks, hurt flinch. */
public final class MobAnims {
	private static final RawAnimation IDLE = RawAnimation.begin().thenLoop("misc.idle");
	private static final RawAnimation WALK = RawAnimation.begin().thenLoop("move.walk");

	private MobAnims() {
	}

	public static <T extends LivingEntity & GeoEntity> void register(T e, AnimatableManager.ControllerRegistrar controllers) {
		controllers.add(
				new AnimationController<T>("main", 4, test -> {
					double dx = e.getX() - e.xo, dz = e.getZ() - e.zo;
					double v = Math.sqrt(dx * dx + dz * dz);
					if (v > 0.008) {
						test.setControllerSpeed((float) Mth.clamp(v / 0.09, 0.7, 2.2));
						return test.setAndContinue(WALK);
					}
					test.setControllerSpeed(1.0f);
					return test.setAndContinue(IDLE);
				}),
				new AnimationController<T>("action", 2, test -> PlayState.STOP)
						.triggerableAnim("attack", RawAnimation.begin().thenPlay("attack.melee"))
						.triggerableAnim("cast", RawAnimation.begin().thenPlay("attack.cast"))
						.triggerableAnim("slam", RawAnimation.begin().thenPlay("attack.slam"))
						.triggerableAnim("leap", RawAnimation.begin().thenPlay("attack.slam"))
						.triggerableAnim("roar", RawAnimation.begin().thenPlay("attack.roar")),
				new AnimationController<T>("hurt", 0, test -> PlayState.STOP)
						.triggerableAnim("hurt", RawAnimation.begin().thenPlay("misc.hurt")));
	}
}
