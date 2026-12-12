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

/** Magic projectile with several looks: amethyst crystal (Colossus), soul bolt, molten ingot, star, poison bomb, frost shard.
 * Can home in for a short while; bombs and ingots fly in an arc. */
public class CrystalShard extends AbstractHurtingProjectile implements GeoEntity {
	private static final RawAnimation SPIN = RawAnimation.begin().thenLoop("misc.idle");
	private final AnimatableInstanceCache cache = GeckoLibUtil.createInstanceCache(this);
	private float damage = 4.0f;
	private @Nullable Entity homing;
	private int homingTicks;
	private double speed = 0.9;
	private boolean arcing;
	private boolean harmless;

	/** A shard that is only there to be seen (the Colossus's meteors deal their damage on the floor). */
	public CrystalShard harmless() {
		this.harmless = true;
		return this;
	}

	public enum Kind { AMETHYST, SOUL, FIRE, STAR, POISON, FROST }

	private static final net.minecraft.network.syncher.EntityDataAccessor<Byte> KIND =
			net.minecraft.network.syncher.SynchedEntityData.defineId(CrystalShard.class, net.minecraft.network.syncher.EntityDataSerializers.BYTE);

	@Override
	protected void defineSynchedData(net.minecraft.network.syncher.SynchedEntityData.Builder builder) {
		super.defineSynchedData(builder);
		builder.define(KIND, (byte) 0);
	}

	public Kind kind() {
		return Kind.values()[Math.max(0, Math.min(Kind.values().length - 1, this.entityData.get(KIND)))];
	}

	public CrystalShard kind(Kind kind) {
		this.entityData.set(KIND, (byte) kind.ordinal());
		return this;
	}

	/** Arcing throw (bombs, molten ingots): gravity, no homing. */
	public static CrystalShard lob(ServerLevel level, LivingEntity owner, Vec3 from, Vec3 target, float damage, Kind kind) {
		CrystalShard s = new CrystalShard(ModEntities.CRYSTAL_SHARD, level);
		s.setOwner(owner);
		s.kind(kind);
		s.setPos(from.x, from.y, from.z);
		s.damage = damage;
		s.arcing = true;
		Vec3 d = target.subtract(from);
		double flat = Math.sqrt(d.x * d.x + d.z * d.z);
		double t = Math.max(10, flat / 0.55);
		s.setDeltaMovement(d.x / t, d.y / t + 0.04 * t / 2, d.z / t);
		level.addFreshEntity(s);
		return s;
	}

	public static CrystalShard fire(ServerLevel level, LivingEntity owner, Vec3 from, Vec3 dir, double speed, float damage, @Nullable Entity homing, Kind kind) {
		CrystalShard s = fire(level, owner, from, dir, speed, damage, homing);
		s.kind(kind);
		return s;
	}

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
			Abilities.fx(level, trail(), this.getX(), this.getY() + 0.25, this.getZ(), 2, 0.08, 0.08, 0.08, 0.01);
		}
		super.tick();
		if (this.arcing) {
			this.setDeltaMovement(this.getDeltaMovement().add(0, -0.04, 0));
		} else {
			this.setDeltaMovement(this.getDeltaMovement().normalize().scale(this.speed));
		}
	}

	@Override
	protected boolean canHitEntity(Entity target) {
		if (this.harmless || !super.canHitEntity(target) || target == this.getOwner()) return false;
		if (this.getOwner() instanceof net.minecraft.world.entity.player.Player) {
			return !(target instanceof net.minecraft.world.entity.player.Player) && target instanceof net.minecraft.world.entity.LivingEntity;
		}
		return !(target instanceof Monster);
	}

	@Override
	protected void onHitEntity(EntityHitResult result) {
		if (this.level() instanceof ServerLevel level) {
			result.getEntity().hurtServer(level, this.damageSources().indirectMagic(this, this.getOwner()), this.damage);
			if (result.getEntity() instanceof LivingEntity le) {
				switch (this.kind()) {
					case SOUL -> le.addEffect(new net.minecraft.world.effect.MobEffectInstance(net.minecraft.world.effect.MobEffects.WITHER, 60, 0), this.getOwner());
					case FIRE -> le.igniteForSeconds(4);
					case STAR -> le.addEffect(new net.minecraft.world.effect.MobEffectInstance(net.minecraft.world.effect.MobEffects.GLOWING, 100, 0), this.getOwner());
					case POISON -> le.addEffect(new net.minecraft.world.effect.MobEffectInstance(net.minecraft.world.effect.MobEffects.POISON, 80, 0), this.getOwner());
					case FROST -> {
						le.addEffect(new net.minecraft.world.effect.MobEffectInstance(net.minecraft.world.effect.MobEffects.SLOWNESS, 60, 1), this.getOwner());
						le.setTicksFrozen(Math.min(le.getTicksRequiredToFreeze() + 60, le.getTicksFrozen() + 80));
					}
					default -> {
					}
				}
			}
		}
	}

	@Override
	protected void onHit(HitResult result) {
		super.onHit(result);
		if (this.level() instanceof ServerLevel level) {
			double x = this.getX(), y = this.getY(), z = this.getZ();
			switch (this.kind()) {
				case AMETHYST -> {
					Abilities.fx(level, Abilities.dust(0xE0A8FF, 1.6f), x, y, z, 14, 0.2, 0.2, 0.2, 0.08);
					Abilities.fx(level, ParticleTypes.END_ROD, x, y, z, 4, 0.1, 0.1, 0.1, 0.06);
					level.playSound(null, x, y, z, SoundEvents.AMETHYST_CLUSTER_BREAK, SoundSource.HOSTILE, 1.0f, 1.2f);
				}
				case SOUL -> {
					Abilities.fx(level, ParticleTypes.SOUL_FIRE_FLAME, x, y, z, 16, 0.25, 0.25, 0.25, 0.04);
					Abilities.fx(level, ParticleTypes.SOUL, x, y, z, 6, 0.2, 0.2, 0.2, 0.03);
					level.playSound(null, x, y, z, SoundEvents.SOUL_ESCAPE.value(), SoundSource.HOSTILE, 1.2f, 0.8f);
				}
				case FIRE -> {
					Abilities.fx(level, ParticleTypes.LAVA, x, y, z, 8, 0.3, 0.2, 0.3, 0.1);
					Abilities.fx(level, ParticleTypes.FLAME, x, y, z, 16, 0.3, 0.2, 0.3, 0.05);
					level.playSound(null, x, y, z, SoundEvents.FIRECHARGE_USE, SoundSource.HOSTILE, 1.0f, 0.8f);
					if (this.arcing) {
						for (LivingEntity e : level.getEntitiesOfClass(LivingEntity.class, this.getBoundingBox().inflate(2.2),
								e -> e.isAlive() && e != this.getOwner() && !(e instanceof Monster))) {
							e.hurtServer(level, this.damageSources().indirectMagic(this, this.getOwner()), this.damage * 0.6f);
							e.igniteForSeconds(3);
						}
						net.minecraft.core.BlockPos bp = this.blockPosition();
						if (level.getBlockState(bp).isAir() && net.minecraft.world.level.block.BaseFireBlock.canBePlacedAt(level, bp, net.minecraft.core.Direction.UP)) {
							level.setBlockAndUpdate(bp, net.minecraft.world.level.block.BaseFireBlock.getState(level, bp));
						}
					}
				}
				case STAR -> {
					Abilities.fx(level, ParticleTypes.END_ROD, x, y, z, 16, 0.2, 0.2, 0.2, 0.12);
					Abilities.fx(level, ParticleTypes.FIREWORK, x, y, z, 10, 0.1, 0.1, 0.1, 0.12);
					level.playSound(null, x, y, z, SoundEvents.FIREWORK_ROCKET_TWINKLE, SoundSource.HOSTILE, 1.0f, 1.4f);
				}
				case POISON -> {
					Abilities.fx(level, ParticleTypes.ITEM_SLIME, x, y, z, 14, 0.3, 0.2, 0.3, 0.1);
					Abilities.fx(level, ParticleTypes.EXPLOSION, x, y, z, 1, 0, 0, 0, 0);
					level.playSound(null, x, y, z, SoundEvents.GENERIC_EXPLODE.value(), SoundSource.HOSTILE, 0.8f, 1.5f);
					if (this.arcing) {
						net.minecraft.world.entity.AreaEffectCloud c = new net.minecraft.world.entity.AreaEffectCloud(level, x, y, z);
						if (this.getOwner() instanceof LivingEntity o) c.setOwner(o);
						c.setRadius(2.6f);
						c.setDuration(100);
						c.setRadiusPerTick(-0.01f);
						c.setCustomParticle(ParticleTypes.ITEM_SLIME);
						c.addEffect(new net.minecraft.world.effect.MobEffectInstance(net.minecraft.world.effect.MobEffects.POISON, 60, 0));
						level.addFreshEntity(c);
					}
				}
				case FROST -> {
					Abilities.fx(level, ParticleTypes.SNOWFLAKE, x, y, z, 16, 0.25, 0.25, 0.25, 0.06);
					level.playSound(null, x, y, z, SoundEvents.GLASS_BREAK, SoundSource.HOSTILE, 0.8f, 1.6f);
				}
			}
			this.discard();
		}
	}

	@Override
	protected boolean shouldBurn() {
		return false;
	}

	private ParticleOptions trail() {
		return switch (this.kind()) {
			case AMETHYST -> Abilities.dust(0xC060FF, 1.3f);
			case SOUL -> ParticleTypes.SOUL_FIRE_FLAME;
			case FIRE -> ParticleTypes.FLAME;
			case STAR -> ParticleTypes.END_ROD;
			case POISON -> ParticleTypes.ITEM_SLIME;
			case FROST -> ParticleTypes.SNOWFLAKE;
		};
	}

	@Override
	protected @Nullable ParticleOptions getTrailParticle() {
		return this.kind() == Kind.AMETHYST ? ParticleTypes.END_ROD : null;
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
