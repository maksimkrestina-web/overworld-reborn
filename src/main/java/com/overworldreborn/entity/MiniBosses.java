package com.overworldreborn.entity;

import static com.overworldreborn.entity.Abilities.*;

import java.util.List;

import com.overworldreborn.registry.ModEntities;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.world.BossEvent;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.attributes.AttributeSupplier;
import net.minecraft.world.entity.monster.Monster;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.Vec3;

/** Dungeon guardians: one per dungeon, each with a boss bar, an enraged phase and its own attack set. */
public final class MiniBosses {
	private MiniBosses() {
	}

	/** Volley of homing crystal shards fired from above the caster's head. */
	static Ability.Action shardVolley(int count, float damage) {
		return (self, target, level) -> {
			Vec3 from = self.position().add(0, self.getBbHeight() + 0.6, 0);
			for (int i = 0; i < count; i++) {
				double a = Math.PI * 2 * i / count;
				Vec3 dir = new Vec3(Math.cos(a), 0.6, Math.sin(a));
				CrystalShard.fire(level, self, from.add(dir.scale(0.8)), dir, 0.55, damage * self.abilityDamageScale(), target);
			}
			fx(level, ParticleTypes.END_ROD, from.x, from.y, from.z, 30, 0.6, 0.4, 0.6, 0.08);
			sound(level, self, SoundEvents.AMETHYST_BLOCK_RESONATE, 2.0f, 1.4f);
			return true;
		};
	}

	/** Several lightning-free "stars" crash around the target: small explosions of light. */
	static Ability.Action starfall(int count, float damage) {
		return (self, target, level) -> {
			for (int i = 0; i < count; i++) {
				double a = self.getRandom().nextDouble() * Math.PI * 2, r = 1 + self.getRandom().nextDouble() * 3;
				Vec3 p = target.position().add(Math.cos(a) * r, 0, Math.sin(a) * r);
				line(level, p.add(0, 12, 0), p, ParticleTypes.END_ROD);
				fx(level, ParticleTypes.EXPLOSION, p.x, p.y + 0.2, p.z, 1, 0, 0, 0, 0);
				hurtArea(self, level, p, 1.8, damage, 0.3, MobEffects.GLOWING, 100, 0);
			}
			sound(level, self, SoundEvents.FIREWORK_ROCKET_LARGE_BLAST, 2.0f, 0.8f);
			return true;
		};
	}

	/** Raises a ring of skeletal hands (damage + slowness) under every enemy nearby. */
	static Ability.Action graveGrasp(double radius, float damage) {
		return (self, target, level) -> {
			for (LivingEntity e : level.getEntitiesOfClass(LivingEntity.class, self.getBoundingBox().inflate(radius),
					e -> e != self && !(e instanceof Monster) && e.isAlive())) {
				fx(level, ParticleTypes.SOUL, e.getX(), e.getY() + 0.2, e.getZ(), 20, 0.5, 0.1, 0.5, 0.02);
				ring(level, e.position(), 1.2, ParticleTypes.SOUL_FIRE_FLAME, 14);
				e.addEffect(new MobEffectInstance(MobEffects.SLOWNESS, 60, 3), self);
				e.hurtServer(level, self.damageSources().mobAttack(self), damage * self.abilityDamageScale());
			}
			sound(level, self, SoundEvents.WITHER_SKELETON_AMBIENT, 2.0f, 0.6f);
			return true;
		};
	}

	// ================================================================ Forgotten King (necropolis)
	public static class ForgottenKing extends RebornBoss {
		public ForgottenKing(EntityType<? extends Monster> type, Level level) {
			super(type, level, BossEvent.BossBarColor.PURPLE);
			this.xpReward = 200;
		}

		public static AttributeSupplier.Builder createAttributes() {
			return ModMobs.stats(240, 11, 0.27, 10, 0.85, 40);
		}

		@Override
		protected void addAbilities(List<Ability> a) {
			a.add(Ability.of(110, 0, 5, slam(4.5, 12, 1.0, ParticleTypes.SOUL_FIRE_FLAME, MobEffects.WITHER)).anim(ACTION_SLAM));
			a.add(Ability.of(130, 4, 12, dash(1.7, 10, ParticleTypes.SOUL)).anim(ACTION_LEAP));
			a.add(Ability.of(320, 0, 14, summon(() -> EntityType.WITHER_SKELETON, 2, 4)).anim(ACTION_ROAR).delay(120));
			a.add(Ability.of(160, 0, 9, graveGrasp(9, 6)).anim(ACTION_CAST).delay(80));
			a.add(Ability.of(200, 3, 14, pull(1.6, ParticleTypes.SOUL_FIRE_FLAME)).anim(ACTION_CAST).enragedOnly());
			a.add(Ability.of(240, 0, 8, aura(7, MobEffects.WITHER, 80, 1, ParticleTypes.SOUL, SoundEvents.WITHER_AMBIENT)).enragedOnly());
		}

		@Override
		protected void onMeleeHit(ServerLevel level, LivingEntity target) {
			target.addEffect(new MobEffectInstance(MobEffects.WITHER, 80, 0), this);
		}

		@Override
		protected void onEnrage(ServerLevel level) {
			super.onEnrage(level);
			summon(() -> EntityType.SKELETON, 3, 6).use(this, this.getTarget() != null ? this.getTarget() : this, level);
		}
	}

	// ================================================================ Goblin Chieftain (root sanctum)
	public static class GoblinChieftain extends RebornBoss {
		public GoblinChieftain(EntityType<? extends Monster> type, Level level) {
			super(type, level, BossEvent.BossBarColor.GREEN);
		}

		public static AttributeSupplier.Builder createAttributes() {
			return ModMobs.stats(210, 10, 0.31, 6, 0.7, 40);
		}

		@Override
		protected void addAbilities(List<Ability> a) {
			a.add(Ability.of(90, 4, 12, leap(1.1)).anim(ACTION_LEAP));
			a.add(Ability.of(120, 0, 4.5, slam(4, 10, 1.1, ParticleTypes.CAMPFIRE_COSY_SMOKE, MobEffects.SLOWNESS)).anim(ACTION_SLAM));
			a.add(Ability.of(280, 0, 14, summon(() -> ModEntities.FOREST_GOBLIN, 3, 6)).anim(ACTION_ROAR).delay(100));
			a.add(Ability.of(200, 0, 7, roar(7, 1.4, MobEffects.WEAKNESS)).anim(ACTION_ROAR).delay(160));
			a.add(Ability.of(150, 3, 12, cloud(3.5f, 140, MobEffects.POISON, 1)).anim(ACTION_CAST).enragedOnly());
			a.add(Ability.of(400, 0, 14, selfBuff(MobEffects.SPEED, 200, 1, ParticleTypes.ANGRY_VILLAGER)).enragedOnly());
		}

		@Override
		protected void onMeleeHit(ServerLevel level, LivingEntity target) {
			target.addEffect(new MobEffectInstance(MobEffects.WEAKNESS, 80, 0), this);
		}

		@Override
		protected double chaseSpeed() {
			return 1.2;
		}
	}

	// ================================================================ Forge Keeper (flame forge)
	public static class ForgeKeeper extends RebornBoss {
		public ForgeKeeper(EntityType<? extends Monster> type, Level level) {
			super(type, level, BossEvent.BossBarColor.YELLOW);
			this.xpReward = 220;
		}

		public static AttributeSupplier.Builder createAttributes() {
			return ModMobs.stats(280, 13, 0.23, 15, 1.0, 40);
		}

		@Override
		protected void addAbilities(List<Ability> a) {
			a.add(Ability.of(100, 0, 5, slam(5, 13, 1.3, ParticleTypes.LAVA, null)).anim(ACTION_SLAM));
			a.add(Ability.of(140, 3, 12, eruptionLine(10, 9, ParticleTypes.FLAME, null, SoundEvents.BLAZE_SHOOT)).anim(ACTION_SLAM).delay(60));
			a.add(Ability.of(110, 5, 14, fireballs(3)).anim(ACTION_CAST));
			a.add(Ability.of(120, 0, 5, breath(5, 6, ParticleTypes.FLAME, true, null)).anim(ACTION_ROAR).delay(90));
			a.add(Ability.of(240, 0, 14, meteors(5)).anim(ACTION_CAST).enragedOnly());
			a.add(Ability.of(300, 0, 14, summon(() -> ModEntities.MAGMA_SALAMANDER, 2, 4)).anim(ACTION_ROAR).enragedOnly());
		}

		@Override
		protected void onMeleeHit(ServerLevel level, LivingEntity target) {
			target.igniteForSeconds(5);
		}

		@Override
		protected double chaseSpeed() {
			return 0.9;
		}
	}

	// ================================================================ Star Warden (observatory)
	public static class StarWarden extends RebornBoss {
		public StarWarden(EntityType<? extends Monster> type, Level level) {
			super(type, level, BossEvent.BossBarColor.BLUE);
		}

		public static AttributeSupplier.Builder createAttributes() {
			return ModMobs.stats(220, 9, 0.29, 8, 0.75, 40);
		}

		@Override
		protected void addAbilities(List<Ability> a) {
			a.add(Ability.of(100, 4, 14, shardVolley(6, 7)).anim(ACTION_CAST));
			a.add(Ability.of(140, 0, 14, blink(ParticleTypes.END_ROD)).noSight().anim(ACTION_CAST).delay(100));
			a.add(Ability.of(90, 3, 14, beam(8, ParticleTypes.END_ROD, MobEffects.LEVITATION, 30, 0, SoundEvents.BEACON_POWER_SELECT)).anim(ACTION_CAST));
			a.add(Ability.of(180, 0, 14, starfall(5, 7)).anim(ACTION_ROAR).delay(120));
			a.add(Ability.of(130, 0, 5, shardRing(10, 3.5, 7, dust(0xA8D8FF, 1.6f), MobEffects.SLOWNESS)).anim(ACTION_SLAM));
			a.add(Ability.of(200, 0, 14, lightning()).anim(ACTION_CAST).enragedOnly());
			a.add(Ability.of(400, 0, 14, Abilities.heal(30, ParticleTypes.END_ROD)).enragedOnly());
		}

		@Override
		protected void onMeleeHit(ServerLevel level, LivingEntity target) {
			target.addEffect(new MobEffectInstance(MobEffects.GLOWING, 100, 0), this);
		}
	}
}
