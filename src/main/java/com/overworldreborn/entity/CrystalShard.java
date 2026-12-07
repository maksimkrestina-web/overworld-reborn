package com.overworldreborn.entity;

import com.overworldreborn.registry.ModEntities;
import net.minecraft.core.particles.ParticleOptions;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.monster.Monster;
import net.minecraft.world.entity.projectile.hurtingprojectile.AbstractHurtingProjectile;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.EntityHitResult;
import net.minecraft.world.phys.HitResult;
import net.minecraft.world.phys.Vec3;
import org.jspecify.annotations.Nullable;
import software.bernie.geckolib.animatable.GeoEntity;
import software.bernie.geckolib.animatable.instance.AnimatableInstanceCache;
import software.bernie.geckolib.animatable.manager.AnimatableManager;
import software.bernie.geckolib.animation.AnimationController;
import software.bernie.geckolib.animation.RawAnimation;
import software.bernie.geckolib.util.GeckoLibUtil;

/** A spinning amethyst crystal fired by the Colossus. Can home in for a short while; players can punch it back. */
public class CrystalShard extends AbstractHurtingProjectile implements GeoEntity {
	private static final RawAnimation SPIN = RawAnimation.begin().thenLoop("misc.idle");
	private final AnimatableInstanceCache cache = GeckoLibUtil.createInstanceCache(this);
	private float damage = 4.0f;
	private @Nullable Entity homing;
	private int homingTicks;
	private double speed = 0.9;

	public CrystalShard(EntityType<? extends CrystalShard> type, Level level) {
		super(type, level);
		this.accelerationPower = 0.0;
	}

	public static CrystalShard fire(ServerLevel level, LivingEntity owner, Vec3 from, Vec3 dir, double speed, float damage, @Nullable Entity homing) {
		CrystalShard s = new CrystalShard(ModEntities.CRYSTAL_SHARD, level);
		s.setOwner(owner);
		s.setPos(from.x, from.y, from.z);
		s.speed = speed;
		s.damage = damage;
		s.homing = homing;
		s.homingTicks = homing != null ? 28 : 0;
		s.setDeltaMovement(dir.normalize().scale(speed));
		level.addFreshEntity(s);
		return s;
	}

	@Override
	public void tick() {
		if (this.level() instanceof ServerLevel level) {
			if (this.homing != null && this.homingTicks-- > 0 && this.homing.isAlive()) {
				Vec3 want = this.homing.getEyePosition().subtract(0, 0.4, 0).subtract(this.position()).normalize().scale(this.speed);
				this.setDeltaMovement(this.getDeltaMovement().scale(0.86).add(want.scale(0.14)).normalize().scale(this.speed));
			}
			if (this.tickCount > 100) this.discard();
			Abilities.fx(level, Abilities.dust(0xC060FF, 1.3f), this.getX(), this.getY() + 0.25, this.getZ(), 2, 0.08, 0.08, 0.08, 0);
		}
		super.tick();
		this.setDeltaMovement(this.getDeltaMovement().normalize().scale(this.speed));
	}

	@Override
	protected boolean canHitEntity(Entity target) {
		if (!super.canHitEntity(target) || target == this.getOwner()) return false;
		if (this.getOwner() instanceof net.minecraft.world.entity.player.Player) {
			return !(target instanceof net.minecraft.world.entity.player.Player) && target instanceof net.minecraft.world.entity.LivingEntity;
		}
		return !(target instanceof Monster);
	}

	@Override
	protected void onHitEntity(EntityHitResult result) {
		if (this.level() instanceof ServerLevel level) {
			result.getEntity().hurtServer(level, this.damageSources().indirectMagic(this, this.getOwner()), this.damage);
		}
	}

	@Override
	protected void onHit(HitResult result) {
		super.onHit(result);
		if (this.level() instanceof ServerLevel level) {
			Abilities.fx(level, Abilities.dust(0xE0A8FF, 1.6f), this.getX(), this.getY(), this.getZ(), 14, 0.2, 0.2, 0.2, 0.08);
			Abilities.fx(level, ParticleTypes.END_ROD, this.getX(), this.getY(), this.getZ(), 4, 0.1, 0.1, 0.1, 0.06);
			level.playSound(null, this.getX(), this.getY(), this.getZ(), SoundEvents.AMETHYST_CLUSTER_BREAK, SoundSource.HOSTILE, 1.0f, 1.2f);
			this.discard();
		}
	}

	@Override
	protected boolean shouldBurn() {
		return false;
	}

	@Override
	protected @Nullable ParticleOptions getTrailParticle() {
		return ParticleTypes.END_ROD;
	}

	@Override
	public void registerControllers(AnimatableManager.ControllerRegistrar controllers) {
		controllers.add(new AnimationController<CrystalShard>("spin", 0, test -> test.setAndContinue(SPIN)));
	}

	@Override
	public AnimatableInstanceCache getAnimatableInstanceCache() {
		return this.cache;
	}
}
