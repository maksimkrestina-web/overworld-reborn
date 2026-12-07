package com.overworldreborn.entity;

import java.util.List;
import java.util.function.Supplier;

import net.minecraft.core.Holder;
import net.minecraft.core.particles.DustParticleOptions;
import net.minecraft.core.particles.ParticleOptions;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.util.Mth;
import net.minecraft.world.effect.MobEffect;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.AreaEffectCloud;
import net.minecraft.world.entity.EntitySpawnReason;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LightningBolt;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.monster.Monster;
import net.minecraft.world.entity.projectile.hurtingprojectile.LargeFireball;
import net.minecraft.world.entity.projectile.hurtingprojectile.SmallFireball;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;

/** Library of reusable special attacks. */
public final class Abilities {
	private Abilities() {
	}

	/** Particles that are always shown (also with reduced particle settings) and from far away. */
	public static void fx(ServerLevel level, ParticleOptions p, double x, double y, double z, int count, double dx, double dy, double dz, double speed) {
		level.sendParticles(p, true, true, x, y, z, count, dx, dy, dz, speed);
	}

	public static ParticleOptions dust(int rgb, float size) {
		return new DustParticleOptions(rgb, size);
	}

	public static void sound(ServerLevel level, LivingEntity at, SoundEvent sound, float volume, float pitch) {
		level.playSound(null, at.getX(), at.getY(), at.getZ(), sound, SoundSource.HOSTILE, volume, pitch);
	}

	/** Hurts every non-monster living entity in a sphere. */
	public static int hurtArea(RebornMonster self, ServerLevel level, Vec3 center, double radius, float damage, double knock,
							   Holder<MobEffect> effect, int effectTicks, int amplifier) {
		AABB box = new AABB(center.x - radius, center.y - radius, center.z - radius, center.x + radius, center.y + radius, center.z + radius);
		List<LivingEntity> list = level.getEntitiesOfClass(LivingEntity.class, box,
				e -> e != self && e.isAlive() && !(e instanceof Monster) && e.distanceToSqr(center) <= radius * radius);
		for (LivingEntity e : list) {
			e.hurtServer(level, self.damageSources().mobAttack(self), damage * self.abilityDamageScale());
			if (knock > 0) {
				double dx = e.getX() - center.x;
				double dz = e.getZ() - center.z;
				double len = Math.max(0.1, Math.sqrt(dx * dx + dz * dz));
				e.setDeltaMovement(e.getDeltaMovement().add(dx / len * knock, 0.35 + knock * 0.25, dz / len * knock));
				e.hurtMarked = true;
			}
			if (effect != null) {
				e.addEffect(new MobEffectInstance(effect, effectTicks, amplifier), self);
			}
		}
		return list.size();
	}

	public static void ring(ServerLevel level, Vec3 c, double radius, ParticleOptions particle, int points) {
		for (int i = 0; i < points; i++) {
			double a = Math.PI * 2 * i / points;
			level.sendParticles(particle, c.x + Math.cos(a) * radius, c.y + 0.2, c.z + Math.sin(a) * radius, 2, 0.1, 0.1, 0.1, 0.02);
		}
	}

	public static void line(ServerLevel level, Vec3 from, Vec3 to, ParticleOptions particle) {
		Vec3 d = to.subtract(from);
		int steps = Math.max(2, (int) (d.length() * 3));
		for (int i = 0; i <= steps; i++) {
			Vec3 p = from.add(d.scale(i / (double) steps));
			level.sendParticles(particle, p.x, p.y, p.z, 1, 0.02, 0.02, 0.02, 0.0);
		}
	}

	/** Jumps towards the target. */
	public static Ability.Action leap(double strength) {
		return (self, target, level) -> {
			if (!self.onGround()) return false;
			Vec3 d = target.position().subtract(self.position());
			Vec3 h = new Vec3(d.x, 0, d.z).normalize().scale(strength);
			self.setDeltaMovement(h.x, 0.45 + strength * 0.2, h.z);
			self.hurtMarked = true;
			sound(level, self, SoundEvents.RAVAGER_STEP, 1.0f, 1.4f);
			return true;
		};
	}

	/** Charges through the target, hurting everything on the way. */
	public static Ability.Action dash(double strength, float damage, ParticleOptions trail) {
		return (self, target, level) -> {
			Vec3 d = target.position().subtract(self.position());
			Vec3 h = new Vec3(d.x, 0, d.z).normalize();
			Vec3 start = self.position().add(0, 1, 0);
			self.setDeltaMovement(h.x * strength, 0.2, h.z * strength);
			self.hurtMarked = true;
			line(level, start, start.add(h.scale(strength * 3)), trail);
			hurtArea(self, level, target.position(), 2.0, damage, 0.6, null, 0, 0);
			sound(level, self, SoundEvents.PLAYER_ATTACK_SWEEP, 1.0f, 0.8f);
			return true;
		};
	}

	/** Ground slam around itself. */
	public static Ability.Action slam(double radius, float damage, double knock, ParticleOptions particle, Holder<MobEffect> effect) {
		return (self, target, level) -> {
			Vec3 c = self.position();
			for (double r = 1; r <= radius; r += 1) ring(level, c, r, particle, (int) (r * 10));
			level.sendParticles(ParticleTypes.EXPLOSION, c.x, c.y + 0.5, c.z, 2, 0.5, 0.2, 0.5, 0.0);
			sound(level, self, SoundEvents.ZOMBIE_ATTACK_IRON_DOOR, 1.6f, 0.6f);
			hurtArea(self, level, c, radius, damage, knock, effect, 80, 1);
			return true;
		};
	}

	/** Instant magic ray to the target. */
	public static Ability.Action beam(float damage, ParticleOptions particle, Holder<MobEffect> effect, int ticks, int amp, SoundEvent sound) {
		return (self, target, level) -> {
			Vec3 from = self.getEyePosition();
			Vec3 to = target.getEyePosition().add(0, -0.3, 0);
			line(level, from, to, particle);
			target.hurtServer(level, self.damageSources().indirectMagic(self, self), damage);
			if (effect != null) target.addEffect(new MobEffectInstance(effect, ticks, amp), self);
			sound(level, self, sound, 1.2f, 1.0f);
			return true;
		};
	}

	/** Shards burst out of the ground around the target after a short delay-free warning ring. */
	public static Ability.Action shardRing(int count, double radius, float damage, ParticleOptions particle, Holder<MobEffect> effect) {
		return (self, target, level) -> {
			Vec3 c = target.position();
			for (int i = 0; i < count; i++) {
				double a = Math.PI * 2 * i / count;
				Vec3 p = c.add(Math.cos(a) * radius * self.getRandom().nextDouble(), 0, Math.sin(a) * radius * self.getRandom().nextDouble());
				level.sendParticles(particle, p.x, p.y + 0.5, p.z, 12, 0.15, 0.6, 0.15, 0.05);
				hurtArea(self, level, p, 1.4, damage, 0.2, effect, 60, 0);
			}
			sound(level, self, SoundEvents.AMETHYST_CLUSTER_BREAK, 1.5f, 0.7f);
			return true;
		};
	}

	/** A line of eruptions from the caster to the target (roots, ice, wind...). */
	public static Ability.Action eruptionLine(int length, float damage, ParticleOptions particle, Holder<MobEffect> effect, SoundEvent sound) {
		return (self, target, level) -> {
			Vec3 start = self.position();
			Vec3 dir = target.position().subtract(start);
			dir = new Vec3(dir.x, 0, dir.z).normalize();
			for (int i = 1; i <= length; i++) {
				Vec3 p = start.add(dir.scale(i * 1.2));
				level.sendParticles(particle, p.x, p.y + 0.3, p.z, 10, 0.25, 0.5, 0.25, 0.03);
				hurtArea(self, level, p, 1.3, damage, 0.15, effect, 60, 1);
			}
			sound(level, self, sound, 1.4f, 0.9f);
			return true;
		};
	}

	public static Ability.Action fireballs(int count) {
		return (self, target, level) -> {
			for (int i = 0; i < count; i++) {
				Vec3 d = target.getEyePosition().subtract(self.getEyePosition());
				Vec3 m = new Vec3(d.x + self.getRandom().triangle(0, 2.0), d.y, d.z + self.getRandom().triangle(0, 2.0)).normalize();
				SmallFireball fb = new SmallFireball(level, self, m);
				fb.setPos(self.getX(), self.getEyeY() - 0.2, self.getZ());
				level.addFreshEntity(fb);
			}
			sound(level, self, SoundEvents.BLAZE_SHOOT, 1.2f, 0.8f);
			return true;
		};
	}

	/** Large fireballs falling from the sky around the target. */
	public static Ability.Action meteors(int count) {
		return (self, target, level) -> {
			for (int i = 0; i < count; i++) {
				double x = target.getX() + self.getRandom().triangle(0, 6.0);
				double z = target.getZ() + self.getRandom().triangle(0, 6.0);
				LargeFireball fb = new LargeFireball(level, self, new Vec3(0, -1, 0), 1);
				fb.setPos(x, target.getY() + 18 + i * 2, z);
				level.addFreshEntity(fb);
			}
			sound(level, self, SoundEvents.GHAST_SHOOT, 1.5f, 0.6f);
			return true;
		};
	}

	/** Cone of flames or frost in front of the caster. */
	public static Ability.Action breath(double range, float damage, ParticleOptions particle, boolean fire, Holder<MobEffect> effect) {
		return (self, target, level) -> {
			Vec3 eye = self.getEyePosition();
			Vec3 dir = target.getEyePosition().subtract(eye).normalize();
			for (int i = 1; i <= (int) (range * 3); i++) {
				Vec3 p = eye.add(dir.scale(i / 3.0));
				level.sendParticles(particle, p.x, p.y, p.z, 3, 0.15 * i / 3.0, 0.15 * i / 3.0, 0.15 * i / 3.0, 0.01);
			}
			List<LivingEntity> list = level.getEntitiesOfClass(LivingEntity.class, self.getBoundingBox().inflate(range),
					e -> e != self && !(e instanceof Monster) && e.isAlive());
			for (LivingEntity e : list) {
				Vec3 to = e.getEyePosition().subtract(eye);
				if (to.length() <= range && to.normalize().dot(dir) > 0.8) {
					e.hurtServer(level, self.damageSources().mobAttack(self), damage * self.abilityDamageScale());
					if (fire) e.igniteForSeconds(4);
					if (effect != null) e.addEffect(new MobEffectInstance(effect, 80, 1), self);
				}
			}
			sound(level, self, fire ? SoundEvents.BLAZE_SHOOT : SoundEvents.POWDER_SNOW_BREAK, 1.3f, 0.6f);
			return true;
		};
	}

	/** Summons helpers next to the caster. */
	public static Ability.Action summon(Supplier<? extends EntityType<? extends Mob>> type, int count, int maxNearby) {
		return (self, target, level) -> {
			EntityType<? extends Mob> t = type.get();
			int nearby = level.getEntities(t, self.getBoundingBox().inflate(24), e -> e.isAlive()).size();
			if (nearby >= maxNearby) return false;
			for (int i = 0; i < count; i++) {
				Mob m = t.create(level, EntitySpawnReason.MOB_SUMMONED);
				if (m == null) continue;
				double a = Math.PI * 2 * i / count;
				m.setPos(self.getX() + Math.cos(a) * 2.5, self.getY() + 0.5, self.getZ() + Math.sin(a) * 2.5);
				m.setTarget(target);
				level.addFreshEntity(m);
				level.sendParticles(ParticleTypes.POOF, m.getX(), m.getY() + 0.5, m.getZ(), 10, 0.3, 0.5, 0.3, 0.02);
			}
			sound(level, self, SoundEvents.EVOKER_PREPARE_SUMMON, 1.5f, 1.0f);
			return true;
		};
	}

	/** Applies an effect to every enemy around the caster. */
	public static Ability.Action aura(double radius, Holder<MobEffect> effect, int ticks, int amp, ParticleOptions particle, SoundEvent sound) {
		return (self, target, level) -> {
			ring(level, self.position(), radius, particle, (int) (radius * 12));
			hurtArea(self, level, self.position().add(0, 1, 0), radius, 0.5f, 0, effect, ticks, amp);
			sound(level, self, sound, 1.5f, 0.8f);
			return true;
		};
	}

	/** Roar: knocks everyone back and weakens them. */
	public static Ability.Action roar(double radius, double knock, Holder<MobEffect> effect) {
		return (self, target, level) -> {
			ring(level, self.position(), radius * 0.5, ParticleTypes.CLOUD, 30);
			ring(level, self.position(), radius, ParticleTypes.CLOUD, 50);
			hurtArea(self, level, self.position(), radius, 2.0f, knock, effect, 100, 1);
			sound(level, self, SoundEvents.RAVAGER_ROAR, 2.0f, 0.7f);
			return true;
		};
	}

	/** Teleports behind the target. */
	public static Ability.Action blink(ParticleOptions particle) {
		return (self, target, level) -> {
			Vec3 look = target.getLookAngle();
			Vec3 dest = target.position().subtract(look.x * 2.5, 0, look.z * 2.5);
			Vec3 from = self.position();
			if (self.randomTeleport(dest.x, dest.y + 0.5, dest.z, true)) {
				level.sendParticles(particle, from.x, from.y + 1, from.z, 30, 0.4, 0.8, 0.4, 0.05);
				level.sendParticles(particle, self.getX(), self.getY() + 1, self.getZ(), 30, 0.4, 0.8, 0.4, 0.05);
				sound(level, self, SoundEvents.ENDERMAN_TELEPORT, 1.0f, 0.8f);
				return true;
			}
			return false;
		};
	}

	/** Pulls the target towards the caster. */
	public static Ability.Action pull(double strength, ParticleOptions particle) {
		return (self, target, level) -> {
			Vec3 d = self.position().subtract(target.position());
			Vec3 v = d.normalize().scale(strength);
			line(level, self.getEyePosition(), target.getEyePosition(), particle);
			target.setDeltaMovement(v.x, 0.3, v.z);
			target.hurtMarked = true;
			sound(level, self, SoundEvents.FISHING_BOBBER_RETRIEVE, 1.5f, 0.6f);
			return true;
		};
	}

	/** Lingering cloud of a harmful effect at the target. */
	public static Ability.Action cloud(float radius, int duration, Holder<MobEffect> effect, int amp) {
		return (self, target, level) -> {
			AreaEffectCloud cloud = new AreaEffectCloud(level, target.getX(), target.getY(), target.getZ());
			cloud.setOwner(self);
			cloud.setRadius(radius);
			cloud.setDuration(duration);
			cloud.setRadiusPerTick(-radius / duration);
			cloud.addEffect(new MobEffectInstance(effect, 80, amp));
			level.addFreshEntity(cloud);
			sound(level, self, SoundEvents.WITCH_THROW, 1.2f, 0.7f);
			return true;
		};
	}

	public static Ability.Action lightning() {
		return (self, target, level) -> {
			LightningBolt bolt = EntityType.LIGHTNING_BOLT.create(level, EntitySpawnReason.TRIGGERED);
			if (bolt == null) return false;
			bolt.setPos(target.getX(), target.getY(), target.getZ());
			level.addFreshEntity(bolt);
			return true;
		};
	}

	/** Heals itself when badly hurt. */
	public static Ability.Action heal(float amount, ParticleOptions particle) {
		return (self, target, level) -> {
			if (self.getHealth() > self.getMaxHealth() * 0.4f) return false;
			self.heal(amount);
			level.sendParticles(particle, self.getX(), self.getY() + 1, self.getZ(), 40, 0.6, 1.0, 0.6, 0.05);
			sound(level, self, SoundEvents.ILLUSIONER_CAST_SPELL, 1.5f, 1.2f);
			return true;
		};
	}

	public static Ability.Action selfBuff(Holder<MobEffect> effect, int ticks, int amp, ParticleOptions particle) {
		return (self, target, level) -> {
			self.addEffect(new MobEffectInstance(effect, ticks, amp));
			level.sendParticles(particle, self.getX(), self.getY() + 1, self.getZ(), 25, 0.6, 1.0, 0.6, 0.03);
			return true;
		};
	}

	/** Sends an action-bar style warning to nearby players. */
	public static void announce(ServerLevel level, LivingEntity at, Component text) {
		for (var p : level.players()) {
			if (p.distanceTo(at) < 48) p.displayClientMessage(text, true);
		}
	}

	public static float lerp(float a, float b, float t) {
		return Mth.lerp(t, a, b);
	}

	public static final Holder<MobEffect> SLOW = MobEffects.SLOWNESS;
	public static final Holder<MobEffect> POISON = MobEffects.POISON;
	public static final Holder<MobEffect> WEAK = MobEffects.WEAKNESS;
}
