package com.overworldreborn.entity;

import static com.overworldreborn.entity.Abilities.*;

import java.util.ArrayList;
import java.util.List;
import java.util.UUID;
import java.util.function.Consumer;

import com.overworldreborn.registry.ModEntities;
import net.minecraft.ChatFormatting;
import net.minecraft.core.particles.ParticleOptions;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.world.BossEvent;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntitySpawnReason;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.ai.attributes.AttributeSupplier;
import net.minecraft.world.entity.monster.Monster;
import net.minecraft.world.entity.monster.Vex;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;

/** Dungeon guardians. Each one has its own mechanic on top of the shared ability system:
 * the King hides behind bone guards, the Chieftain charges into walls, the Keeper overheats, the Warden draws constellations. */
public final class MiniBosses {
	private MiniBosses() {
	}

	/** Base for guardians: a tiny scheduler for multi-stage attacks and helpers. */
	public abstract static class Guardian extends RebornBoss {
		private final List<Object[]> scheduled = new ArrayList<>();

		protected Guardian(EntityType<? extends Monster> type, Level level, BossEvent.BossBarColor color) {
			super(type, level, color);
		}

		/** Hand-made model: its name and how our actions map onto its animations. */
		protected abstract String model();

		protected abstract java.util.Map<String, String> anims();

		protected boolean orbit() {
			return false;
		}

		@Override
		public void registerControllers(software.bernie.geckolib.animatable.manager.AnimatableManager.ControllerRegistrar controllers) {
			BossAnims.register(this, controllers, this.model(), this.anims(), this.orbit());
		}

		@Override
		protected void onStagger(ServerLevel level) {
			super.onStagger(level);
			this.triggerAnim("action", "stagger");
		}

		/** Let the death animation play out before the body disappears. */
		@Override
		protected void tickDeath() {
			++this.deathTime;
			if (this.deathTime >= 70 && !this.level().isClientSide() && !this.isRemoved()) {
				this.level().broadcastEntityEvent(this, (byte) 60);
				this.remove(Entity.RemovalReason.KILLED);
			}
		}

		protected void later(int ticks, Consumer<ServerLevel> task) {
			this.scheduled.add(new Object[] {this.tickCount + ticks, task});
		}

		@SuppressWarnings("unchecked")
		@Override
		protected void customServerAiStep(ServerLevel level) {
			super.customServerAiStep(level);
			for (int i = this.scheduled.size() - 1; i >= 0; i--) {
				Object[] job = this.scheduled.get(i);
				if ((int) job[0] <= this.tickCount) {
					this.scheduled.remove(i);
					if (this.isAlive()) ((Consumer<ServerLevel>) job[1]).accept(level);
				}
			}
		}

		protected void say(ServerLevel level, String key, ChatFormatting color) {
			announce(level, this, Component.translatable("boss.overworld_reborn." + key).withStyle(color));
		}

		protected Mob spawnAt(ServerLevel level, EntityType<? extends Mob> type, Vec3 pos, LivingEntity target, String nameKey) {
			Mob m = type.create(level, EntitySpawnReason.MOB_SUMMONED);
			if (m == null) return null;
			m.setPos(pos.x, pos.y, pos.z);
			m.finalizeSpawn(level, level.getCurrentDifficultyAt(m.blockPosition()), EntitySpawnReason.MOB_SUMMONED, null);
			if (nameKey != null) m.setCustomName(Component.translatable("entity.overworld_reborn." + nameKey));
			if (target != null) m.setTarget(target);
			level.addFreshEntity(m);
			return m;
		}

		/** Enemies (players and their pets) within a radius of a point. */
		protected List<LivingEntity> foes(ServerLevel level, Vec3 c, double r) {
			return level.getEntitiesOfClass(LivingEntity.class, new AABB(c, c).inflate(r),
					e -> e != this && e.isAlive() && !(e instanceof Monster) && e.distanceToSqr(c) <= r * r);
		}

		protected void hit(ServerLevel level, LivingEntity e, float damage) {
			e.hurtServer(level, this.damageSources().mobAttack(this), damage * this.abilityDamageScale());
		}

		protected static double segmentDistance(Vec3 p, Vec3 a, Vec3 b) {
			Vec3 ab = b.subtract(a);
			double t = Math.max(0, Math.min(1, p.subtract(a).dot(ab) / Math.max(1e-6, ab.lengthSqr())));
			return p.distanceTo(a.add(ab.scale(t)));
		}
	}

	// ================================================================ Forgotten King (necropolis)
	/** Soul bolts, royal decrees (marked ground erupts), sword sweeps. At half health he becomes untouchable
	 * while two bone guards live; when enraged, spectral blades join the fight. */
	public static class ForgottenKing extends Guardian {
		private final List<UUID> guards = new ArrayList<>();
		private int guardTimer;

		@Override
		protected String model() {
			return "forgotten_king";
		}

		@Override
		protected java.util.Map<String, String> anims() {
			return java.util.Map.of("attack", "attack_sweep", "cast", "shoot_projectiles", "slam", "attack_slam", "roar", "roar", "leap", "dash_windup", "volley", "ghost_volley", "stagger", "stagger");
		}

		@Override
		protected boolean orbit() {
			return true;
		}

		public ForgottenKing(EntityType<? extends Monster> type, Level level) {
			super(type, level, BossEvent.BossBarColor.PURPLE);
			this.xpReward = 200;
		}

		public static AttributeSupplier.Builder createAttributes() {
			return ModMobs.stats(260, 11, 0.26, 10, 0.85, 40);
		}

		@Override
		protected void addAbilities(List<Ability> a) {
			a.add(Ability.of(70, 0, 4.5, (self, t, level) -> {                                    // wide sword sweep
				Vec3 look = self.getLookAngle();
				for (LivingEntity e : this.foes(level, self.position(), 4.5)) {
					Vec3 to = e.position().subtract(self.position()).normalize();
					if (to.dot(look) > 0.1) {
						this.hit(level, e, 12);
						e.push(to.x * 1.1, 0.35, to.z * 1.1);
						e.hurtMarked = true;
					}
				}
				for (int k = -4; k <= 4; k++) {
					double ang = Math.atan2(look.z, look.x) + k * 0.25;
					fx(level, ParticleTypes.SWEEP_ATTACK, self.getX() + Math.cos(ang) * 2.5, self.getY() + 1.2, self.getZ() + Math.sin(ang) * 2.5, 1, 0, 0, 0, 0);
				}
				sound(level, self, SoundEvents.PLAYER_ATTACK_SWEEP, 1.6f, 0.6f);
				return true;
			}).anim(ACTION_SLAM));
			a.add(Ability.of(110, 3, 14, (self, t, level) -> {                                   // three waves of soul bolts
				for (int w = 0; w < 3; w++) {
					this.later(w * 8, lv -> {
						LivingEntity tg = this.getTarget();
						if (tg == null) return;
						Vec3 from = this.position().add(0, 3.0, 0);
						for (int i = -1; i <= 1; i++) {
							Vec3 dir = tg.getEyePosition().subtract(from).normalize().yRot(i * 0.35f);
							CrystalShard.fire(lv, this, from, dir, 0.6, 6 * this.abilityDamageScale(), tg, CrystalShard.Kind.SOUL);
						}
						sound(lv, this, SoundEvents.WITHER_SHOOT, 1.0f, 1.4f);
					});
				}
				return true;
			}).anim(ACTION_CAST));
			a.add(Ability.of(160, 0, 14, (self, t, level) -> {                                   // royal decree
				List<Vec3> marks = new ArrayList<>();
				marks.add(t.position());
				for (int i = 0; i < 3; i++) {
					double ang = this.getRandom().nextDouble() * Math.PI * 2, r = 2.5 + this.getRandom().nextDouble() * 2.5;
					marks.add(t.position().add(Math.cos(ang) * r, 0, Math.sin(ang) * r));
				}
				for (int k = 0; k < 6; k++) {
					this.later(k * 5, lv -> marks.forEach(m -> ring(lv, m.add(0, 0.1, 0), 1.6, ParticleTypes.SOUL_FIRE_FLAME, 14)));
				}
				this.later(32, lv -> {
					for (Vec3 m : marks) {
						for (int y = 0; y < 8; y++) fx(lv, ParticleTypes.SOUL_FIRE_FLAME, m.x, m.y + y * 0.5, m.z, 6, 0.25, 0.1, 0.25, 0.02);
						fx(lv, ParticleTypes.SOUL, m.x, m.y + 1, m.z, 10, 0.4, 1.0, 0.4, 0.05);
						for (LivingEntity e : this.foes(lv, m, 1.8)) {
							this.hit(lv, e, 10);
							e.addEffect(new MobEffectInstance(MobEffects.WITHER, 80, 1), this);
						}
					}
					sound(lv, this, SoundEvents.SOUL_ESCAPE.value(), 2.5f, 0.5f);
				});
				this.say(level, "king.decree", ChatFormatting.DARK_AQUA);
				return true;
			}).anim(ACTION_ROAR).delay(100));
			a.add(Ability.of(180, 0, 9, (self, t, level) -> {                                    // grave grasp
				for (LivingEntity e : this.foes(level, self.position(), 9)) {
					ring(level, e.position(), 1.0, ParticleTypes.SOUL, 12);
					fx(level, ParticleTypes.SCULK_SOUL, e.getX(), e.getY() + 0.3, e.getZ(), 8, 0.4, 0.2, 0.4, 0.02);
					e.addEffect(new MobEffectInstance(MobEffects.SLOWNESS, 60, 3), this);
					this.hit(level, e, 5);
				}
				sound(level, self, SoundEvents.WARDEN_DIG, 1.5f, 1.2f);
				return true;
			}).anim(ACTION_CAST).delay(120));
			a.add(Ability.of(400, 0, 14, (self, t, level) -> {                                   // spectral blades
				for (int i = 0; i < 3; i++) {
					Vex v = EntityType.VEX.create(level, EntitySpawnReason.MOB_SUMMONED);
					if (v == null) continue;
					v.setPos(self.getX(), self.getY() + 3, self.getZ());
					v.setOwner(this);
					v.setLimitedLife(20 * 15);
					v.setTarget(t);
					v.setCustomName(Component.translatable("entity.overworld_reborn.spectral_blade"));
					level.addFreshEntity(v);
				}
				fx(level, ParticleTypes.SOUL, self.getX(), self.getY() + 3, self.getZ(), 20, 0.6, 0.6, 0.6, 0.05);
				sound(level, self, SoundEvents.EVOKER_PREPARE_SUMMON, 1.5f, 0.6f);
				return true;
			}).anim(ACTION_ROAR).enragedOnly());
		}

		@Override
		protected void telegraphStart(ServerLevel level) {
			fx(level, ParticleTypes.SOUL_FIRE_FLAME, this.getX(), this.getY() + 3.3, this.getZ(), 14, 0.4, 0.3, 0.4, 0.02);
			this.playSound(SoundEvents.WITHER_SKELETON_AMBIENT, 1.2f, 0.6f);
		}

		@Override
		protected ParticleOptions telegraphParticle() {
			return ParticleTypes.SOUL_FIRE_FLAME;
		}

		@Override
		protected void onMeleeHit(ServerLevel level, LivingEntity target) {
			target.addEffect(new MobEffectInstance(MobEffects.WITHER, 80, 0), this);
		}

		@Override
		protected void onEnrage(ServerLevel level) {
			super.onEnrage(level);
			LivingEntity t = this.getTarget();
			for (int i = 0; i < 2; i++) {
				double ang = Math.PI * i + 0.6;
				Mob g = this.spawnAt(level, EntityType.WITHER_SKELETON, this.position().add(Math.cos(ang) * 4, 0.5, Math.sin(ang) * 4), t, "bone_guard");
				if (g != null) {
					g.setPersistenceRequired();
					this.guards.add(g.getUUID());
					fx(level, ParticleTypes.SOUL, g.getX(), g.getY() + 1, g.getZ(), 20, 0.4, 0.8, 0.4, 0.05);
				}
			}
			this.guardTimer = 20 * 25;
			this.say(level, "king.guards", ChatFormatting.DARK_PURPLE);
		}

		@Override
		protected void customServerAiStep(ServerLevel level) {
			super.customServerAiStep(level);
			if (this.guards.isEmpty()) return;
			this.guards.removeIf(id -> {
				Entity e = level.getEntity(id);
				return e == null || !e.isAlive();
			});
			this.guardTimer--;
			if (this.guards.isEmpty() || this.guardTimer <= 0) {
				this.guards.clear();
				this.say(level, "king.exposed", ChatFormatting.GOLD);
				fx(level, ParticleTypes.EXPLOSION, this.getX(), this.getY() + 1.5, this.getZ(), 3, 0.5, 0.5, 0.5, 0);
			} else {
				this.setInvulnerableFor(5);
				if (this.tickCount % 4 == 0) {                                                    // soul chains to the guards
					for (UUID id : this.guards) {
						Entity g = level.getEntity(id);
						if (g != null) line(level, this.position().add(0, 2, 0), g.position().add(0, 1.2, 0), ParticleTypes.SOUL_FIRE_FLAME);
					}
				}
			}
		}
	}

	// ================================================================ Goblin Chieftain (root sanctum)
	/** War drum buffs every monster around, bombs leave poison clouds, the bull charge stuns him if he hits a wall. */
	public static class GoblinChieftain extends Guardian {
		private int chargeTicks;
		private Vec3 chargeDir = Vec3.ZERO;
		private int spinTicks;
		private int stunned;

		@Override
		protected String model() {
			return "goblin_chieftain";
		}

		@Override
		protected java.util.Map<String, String> anims() {
			return java.util.Map.of("attack", "attack_swing", "cast", "throw_axes", "slam", "attack_slam", "roar", "war_cry", "leap", "dash_windup", "spin", "attack_spin", "stagger", "stagger");
		}

		public GoblinChieftain(EntityType<? extends Monster> type, Level level) {
			super(type, level, BossEvent.BossBarColor.GREEN);
		}

		public static AttributeSupplier.Builder createAttributes() {
			return ModMobs.stats(230, 10, 0.3, 6, 0.8, 40);
		}

		@Override
		protected void addAbilities(List<Ability> a) {
			a.add(Ability.of(140, 5, 14, (self, t, level) -> {                                   // bull charge
				Vec3 d = t.position().subtract(self.position());
				this.chargeDir = new Vec3(d.x, 0, d.z).normalize();
				this.chargeTicks = 30;
				sound(level, self, SoundEvents.RAVAGER_ROAR, 1.5f, 1.4f);
				return true;
			}).anim(ACTION_LEAP));
			a.add(Ability.of(120, 4, 14, (self, t, level) -> {                                   // bombs
				for (int i = 0; i < 3; i++) {
					double ang = this.getRandom().nextDouble() * Math.PI * 2, r = i == 0 ? 0 : 2 + this.getRandom().nextDouble() * 2;
					Vec3 to = t.position().add(Math.cos(ang) * r, 0, Math.sin(ang) * r);
					this.later(i * 6, lv -> CrystalShard.lob(lv, this, this.position().add(0, 2.4, 0), to, 6, CrystalShard.Kind.POISON));
				}
				sound(level, self, SoundEvents.WITCH_THROW, 1.2f, 0.7f);
				return true;
			}).anim(ACTION_CAST));
			a.add(Ability.of(260, 0, 14, (self, t, level) -> {                                   // war drum
				for (int beat = 0; beat < 4; beat++) {
					this.later(beat * 8, lv -> {
						sound(lv, this, SoundEvents.NOTE_BLOCK_BASEDRUM.value(), 3.0f, 0.5f);
						ring(lv, this.position().add(0, 0.2, 0), 3 + this.getRandom().nextInt(4), ParticleTypes.NOTE, 16);
					});
				}
				this.later(30, lv -> {
					for (Monster m : lv.getEntitiesOfClass(Monster.class, this.getBoundingBox().inflate(16))) {
						m.addEffect(new MobEffectInstance(MobEffects.SPEED, 200, 1), this);
						m.addEffect(new MobEffectInstance(MobEffects.STRENGTH, 200, 0), this);
						fx(lv, ParticleTypes.ANGRY_VILLAGER, m.getX(), m.getY() + m.getBbHeight(), m.getZ(), 3, 0.3, 0.2, 0.3, 0);
					}
				});
				this.say(level, "chief.drum", ChatFormatting.GREEN);
				return true;
			}).anim(ACTION_ROAR).delay(80));
			a.add(Ability.of(300, 0, 14, summon(() -> ModEntities.FOREST_GOBLIN, 3, 7)).anim(ACTION_ROAR).delay(140));
			a.add(Ability.of(100, 0, 4.5, slam(4, 10, 1.2, ParticleTypes.CAMPFIRE_COSY_SMOKE, MobEffects.SLOWNESS)).anim(ACTION_SLAM));
			a.add(Ability.of(220, 0, 10, (self, t, level) -> {                                   // berserk spin
				this.spinTicks = 60;
				this.triggerAnim("action", "spin");
				this.say(level, "chief.spin", ChatFormatting.RED);
				return true;
			}).anim(ACTION_SLAM).enragedOnly());
		}

		@Override
		protected boolean canUseAbilities() {
			return super.canUseAbilities() && this.chargeTicks <= 0 && this.spinTicks <= 0 && this.stunned <= 0;
		}

		@Override
		protected void customServerAiStep(ServerLevel level) {
			super.customServerAiStep(level);
			if (this.chargeTicks > 0) {
				this.chargeTicks--;
				this.setDeltaMovement(this.chargeDir.x * 0.75, this.getDeltaMovement().y, this.chargeDir.z * 0.75);
				this.setYRot((float) (Math.atan2(-this.chargeDir.x, this.chargeDir.z) * 180 / Math.PI));
				this.yBodyRot = this.getYRot();
				fx(level, ParticleTypes.CLOUD, this.getX(), this.getY() + 0.2, this.getZ(), 3, 0.4, 0.1, 0.4, 0.01);
				for (LivingEntity e : this.foes(level, this.position().add(0, 1, 0), 1.8)) {
					this.hit(level, e, 11);
					e.push(this.chargeDir.x * 1.6, 0.5, this.chargeDir.z * 1.6);
					e.hurtMarked = true;
					this.chargeTicks = 0;
				}
				if (this.horizontalCollision && this.chargeTicks > 0) {                            // smashed into a wall: stunned
					this.chargeTicks = 0;
					this.stunned = 80;
					this.triggerAnim("action", "stagger");
					this.addEffect(new MobEffectInstance(MobEffects.SLOWNESS, 80, 10));
					fx(level, ParticleTypes.EXPLOSION, this.getX(), this.getY() + 1.5, this.getZ(), 2, 0.4, 0.4, 0.4, 0);
					sound(level, this, SoundEvents.ANVIL_LAND, 1.5f, 0.5f);
					this.say(level, "chief.stunned", ChatFormatting.GOLD);
				}
			}
			if (this.stunned > 0) {
				this.stunned--;
				if (this.tickCount % 5 == 0) {
					for (int k = 0; k < 5; k++) {
						double ang = k * Math.PI * 2 / 5 + this.tickCount * 0.3;
						fx(level, ParticleTypes.CRIT, this.getX() + Math.cos(ang), this.getY() + 2.8, this.getZ() + Math.sin(ang), 1, 0, 0, 0, 0);
					}
				}
			}
			if (this.spinTicks > 0) {
				this.spinTicks--;
				this.setYRot(this.getYRot() + 40);
				this.yBodyRot = this.getYRot();
				LivingEntity t = this.getTarget();
				if (t != null) {
					Vec3 d = t.position().subtract(this.position()).normalize();
					this.setDeltaMovement(d.x * 0.25, this.getDeltaMovement().y, d.z * 0.25);
				}
				if (this.spinTicks % 5 == 0) {
					for (LivingEntity e : this.foes(level, this.position(), 3.2)) this.hit(level, e, 5);
					ring(level, this.position().add(0, 1, 0), 2.8, ParticleTypes.SWEEP_ATTACK, 6);
					sound(level, this, SoundEvents.PLAYER_ATTACK_SWEEP, 1.0f, 0.7f);
				}
			}
		}

		@Override
		public boolean hurtServer(ServerLevel level, DamageSource source, float amount) {
			return super.hurtServer(level, source, this.stunned > 0 ? amount * 1.6f : amount);
		}

		@Override
		protected void telegraphStart(ServerLevel level) {
			fx(level, ParticleTypes.ANGRY_VILLAGER, this.getX(), this.getY() + 2.9, this.getZ(), 3, 0.4, 0.2, 0.4, 0);
			this.playSound(SoundEvents.PIGLIN_BRUTE_ANGRY, 1.3f, 0.8f);
		}

		@Override
		protected ParticleOptions telegraphParticle() {
			return dust(0x9ADF4A, 1.6f);
		}

		@Override
		protected void onMeleeHit(ServerLevel level, LivingEntity target) {
			target.addEffect(new MobEffectInstance(MobEffects.WEAKNESS, 80, 0), this);
		}

		@Override
		protected double chaseSpeed() {
			return 1.15;
		}
	}

	// ================================================================ Forge Keeper (flame forge)
	/** Heavy armour (takes 40% less damage) until the furnace overheats: then it vents steam, cannot attack and takes double damage. */
	public static class ForgeKeeper extends Guardian {
		private int heat;
		private int venting;

		@Override
		protected String model() {
			return "forge_keeper";
		}

		@Override
		protected java.util.Map<String, String> anims() {
			return java.util.Map.of("attack", "attack_smash", "cast", "shoot_fireball", "slam", "attack_slam", "roar", "war_cry", "leap", "dash_windup", "overheat", "overheat", "stagger", "stagger");
		}

		public ForgeKeeper(EntityType<? extends Monster> type, Level level) {
			super(type, level, BossEvent.BossBarColor.YELLOW);
			this.xpReward = 220;
		}

		public static AttributeSupplier.Builder createAttributes() {
			return ModMobs.stats(300, 13, 0.22, 12, 1.0, 40);
		}

		@Override
		protected void addAbilities(List<Ability> a) {
			a.add(Ability.of(110, 0, 12, (self, t, level) -> {                                   // hammer quake: three fissures
				Vec3 base = new Vec3(t.getX() - self.getX(), 0, t.getZ() - self.getZ()).normalize();
				for (int k = -1; k <= 1; k++) {
					Vec3 dir = base.yRot(k * 0.5f);
					for (int step = 1; step <= 10; step++) {
						final Vec3 p = self.position().add(dir.scale(step * 1.1));
						this.later(step * 2, lv -> {
							fx(lv, ParticleTypes.LAVA, p.x, p.y + 0.2, p.z, 2, 0.2, 0.1, 0.2, 0.1);
							fx(lv, ParticleTypes.FLAME, p.x, p.y + 0.3, p.z, 6, 0.25, 0.4, 0.25, 0.03);
							for (LivingEntity e : this.foes(lv, p, 1.1)) {
								this.hit(lv, e, 8);
								e.igniteForSeconds(4);
								e.push(0, 0.5, 0);
								e.hurtMarked = true;
							}
						});
					}
				}
				fx(level, ParticleTypes.EXPLOSION, self.getX(), self.getY() + 0.3, self.getZ(), 2, 0.6, 0.1, 0.6, 0);
				sound(level, self, SoundEvents.ANVIL_LAND, 2.0f, 0.5f);
				return true;
			}).anim(ACTION_SLAM));
			a.add(Ability.of(120, 4, 14, (self, t, level) -> {                                   // molten ingots
				for (int i = 0; i < 4; i++) {
					double ang = this.getRandom().nextDouble() * Math.PI * 2, r = i == 0 ? 0 : 1.5 + this.getRandom().nextDouble() * 3;
					Vec3 to = t.position().add(Math.cos(ang) * r, 0, Math.sin(ang) * r);
					this.later(i * 5, lv -> CrystalShard.lob(lv, this, this.position().add(0, 2.2, 0), to, 7, CrystalShard.Kind.FIRE));
				}
				sound(level, self, SoundEvents.BLAZE_SHOOT, 1.4f, 0.6f);
				return true;
			}).anim(ACTION_CAST));
			a.add(Ability.of(130, 0, 5.5, breath(5.5, 6, ParticleTypes.FLAME, true, null)).anim(ACTION_ROAR).delay(90));
			a.add(Ability.of(260, 0, 14, meteors(5)).anim(ACTION_CAST).enragedOnly());
			a.add(Ability.of(320, 0, 14, summon(() -> ModEntities.MAGMA_SALAMANDER, 2, 4)).anim(ACTION_ROAR).enragedOnly());
		}

		@Override
		protected boolean canUseAbilities() {
			return super.canUseAbilities() && this.venting <= 0;
		}

		@Override
		protected void customServerAiStep(ServerLevel level) {
			super.customServerAiStep(level);
			if (this.getTarget() == null) return;
			if (this.venting > 0) {
				this.venting--;
				this.setDeltaMovement(0, this.getDeltaMovement().y, 0);
				if (this.tickCount % 3 == 0) {
					Vec3 back = this.position().add(this.getLookAngle().scale(-0.6));
					fx(level, ParticleTypes.CLOUD, back.x, this.getY() + 3.0, back.z, 6, 0.6, 0.3, 0.6, 0.08);
					fx(level, ParticleTypes.LARGE_SMOKE, back.x, this.getY() + 2.8, back.z, 3, 0.4, 0.2, 0.4, 0.03);
				}
				if (this.venting % 20 == 0) sound(level, this, SoundEvents.LAVA_EXTINGUISH, 1.5f, 0.6f);
				if (this.venting == 0) {                                                        // cooled down: blast of heat
					for (LivingEntity e : this.foes(level, this.position(), 5)) {
						this.hit(level, e, 7);
						e.igniteForSeconds(3);
					}
					ring(level, this.position().add(0, 0.3, 0), 4.5, ParticleTypes.FLAME, 30);
					sound(level, this, SoundEvents.BLAZE_SHOOT, 2.0f, 0.4f);
				}
			} else if (++this.heat >= (this.isEnragedState() ? 300 : 420)) {
				this.heat = 0;
				this.venting = 90;
				this.triggerAnim("action", "overheat");
				this.pendingAbility = -1;
				this.say(level, "keeper.vent", ChatFormatting.GOLD);
			}
		}

		@Override
		public boolean hurtServer(ServerLevel level, DamageSource source, float amount) {
			return super.hurtServer(level, source, amount * (this.venting > 0 ? 2.0f : 0.6f));
		}

		@Override
		protected void telegraphStart(ServerLevel level) {
			fx(level, ParticleTypes.LAVA, this.getX(), this.getY() + 2.6, this.getZ(), 6, 0.5, 0.2, 0.5, 0.1);
			this.playSound(SoundEvents.FURNACE_FIRE_CRACKLE, 2.0f, 0.6f);
		}

		@Override
		protected ParticleOptions telegraphParticle() {
			return ParticleTypes.FLAME;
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
	/** Star bolts, constellations that burn whoever stands on their lines, a gravity well; when enraged, mirror images and starfall. */
	public static class StarWarden extends Guardian {
		private boolean illusion;
		private int lifetime;

		@Override
		protected String model() {
			return "star_warden";
		}

		@Override
		protected java.util.Map<String, String> anims() {
			return java.util.Map.of("attack", "attack_slash", "cast", "star_volley", "slam", "attack_slam", "roar", "starfall", "leap", "dash_windup", "stagger", "stagger");
		}

		@Override
		protected boolean orbit() {
			return true;
		}

		public StarWarden(EntityType<? extends Monster> type, Level level) {
			super(type, level, BossEvent.BossBarColor.BLUE);
		}

		public static AttributeSupplier.Builder createAttributes() {
			return ModMobs.stats(230, 9, 0.28, 8, 0.75, 40);
		}

		@Override
		protected boolean isMinion() {
			return this.illusion;
		}

		@Override
		protected boolean allowAbility(int index) {
			return !this.illusion || index == 0;
		}

		@Override
		protected void addAbilities(List<Ability> a) {
			a.add(Ability.of(90, 3, 14, (self, t, level) -> {                                    // fan of homing stars
				Vec3 from = self.position().add(0, 3.1, 0);
				Vec3 dir = t.getEyePosition().subtract(from).normalize();
				int n = this.illusion ? 2 : 5;
				for (int i = 0; i < n; i++) {
					Vec3 d = dir.yRot((i - (n - 1) / 2f) * 0.3f).add(0, 0.25, 0);
					CrystalShard.fire(level, this, from, d, 0.55, (this.illusion ? 1 : 6) * this.abilityDamageScale(), t, CrystalShard.Kind.STAR);
				}
				sound(level, self, SoundEvents.FIREWORK_ROCKET_LAUNCH, 1.4f, 1.3f);
				return true;
			}).anim(ACTION_CAST));
			a.add(Ability.of(170, 0, 14, (self, t, level) -> {                                   // constellation
				Vec3 c = t.position();
				Vec3[] pts = new Vec3[5];
				double rot = this.getRandom().nextDouble() * Math.PI;
				for (int i = 0; i < 5; i++) {
					double ang = rot + i * Math.PI * 2 / 5;
					pts[i] = c.add(Math.cos(ang) * 4.5, 0.6, Math.sin(ang) * 4.5);
				}
				for (int k = 0; k < 6; k++) {
					this.later(k * 5, lv -> {
						for (Vec3 p : pts) fx(lv, ParticleTypes.END_ROD, p.x, p.y + 1.5, p.z, 4, 0.05, 1.2, 0.05, 0);
					});
				}
				for (int k = 0; k < 8; k++) {
					final int kk = k;
					this.later(32 + k * 5, lv -> {
						for (int i = 0; i < 5; i++) {
							Vec3 a1 = pts[i], b1 = pts[(i + 2) % 5];
							line(lv, a1, b1, kk % 2 == 0 ? ParticleTypes.END_ROD : dust(0xFFE880, 1.3f));
							for (LivingEntity e : this.foes(lv, c, 7)) {
								if (segmentDistance(e.position().add(0, 0.6, 0), a1, b1) < 0.9) {
									this.hit(lv, e, 4);
									e.addEffect(new MobEffectInstance(MobEffects.SLOWNESS, 30, 1), this);
								}
							}
						}
						if (kk == 0) sound(lv, this, SoundEvents.BEACON_ACTIVATE, 2.0f, 1.6f);
					});
				}
				this.say(level, "warden.constellation", ChatFormatting.AQUA);
				return true;
			}).anim(ACTION_ROAR).delay(80));
			a.add(Ability.of(200, 3, 12, (self, t, level) -> {                                   // gravity well
				Vec3 c = self.position();
				for (int k = 0; k < 4; k++) {
					this.later(k * 4, lv -> {
						for (LivingEntity e : this.foes(lv, c, 12)) {
							Vec3 d = c.subtract(e.position()).normalize();
							e.push(d.x * 0.45, 0.05, d.z * 0.45);
							e.hurtMarked = true;
						}
						ring(lv, c.add(0, 0.5, 0), 6 - this.getRandom().nextInt(3), ParticleTypes.REVERSE_PORTAL, 24);
					});
				}
				this.later(22, lv -> {
					for (LivingEntity e : this.foes(lv, c, 4)) {
						this.hit(lv, e, 7);
						e.addEffect(new MobEffectInstance(MobEffects.LEVITATION, 30, 1), this);
					}
					fx(lv, ParticleTypes.END_ROD, c.x, c.y + 1, c.z, 30, 0.2, 0.2, 0.2, 0.3);
					sound(lv, this, SoundEvents.ENDER_DRAGON_FLAP, 2.0f, 1.6f);
				});
				return true;
			}).anim(ACTION_CAST));
			a.add(Ability.of(150, 0, 14, blink(ParticleTypes.END_ROD)).noSight().anim(ACTION_CAST).delay(100));
			a.add(Ability.of(400, 0, 14, (self, t, level) -> {                                   // mirror images
				for (int i = 0; i < 2; i++) {
					StarWarden copy = ModEntities.STAR_WARDEN.create(level, EntitySpawnReason.MOB_SUMMONED);
					if (copy == null) continue;
					copy.illusion = true;
					copy.lifetime = 20 * 20;
					double ang = Math.PI * i + 1;
					copy.setPos(self.getX() + Math.cos(ang) * 5, self.getY(), self.getZ() + Math.sin(ang) * 5);
					copy.setHealth(1);
					copy.setTarget(t);
					level.addFreshEntity(copy);
					fx(level, ParticleTypes.END_ROD, copy.getX(), copy.getY() + 1.5, copy.getZ(), 20, 0.4, 1.0, 0.4, 0.05);
				}
				blink(ParticleTypes.END_ROD).use(self, t, level);
				this.say(level, "warden.mirror", ChatFormatting.AQUA);
				return true;
			}).noSight().anim(ACTION_ROAR).enragedOnly());
			a.add(Ability.of(220, 0, 14, (self, t, level) -> {                                   // starfall
				for (int i = 0; i < 6; i++) {
					this.later(i * 4, lv -> {
						LivingEntity tg = this.getTarget();
						if (tg == null) return;
						double ang = this.getRandom().nextDouble() * Math.PI * 2, r = this.getRandom().nextDouble() * 3;
						Vec3 p = tg.position().add(Math.cos(ang) * r, 0, Math.sin(ang) * r);
						line(lv, p.add(0, 10, 0), p, ParticleTypes.END_ROD);
						fx(lv, ParticleTypes.FIREWORK, p.x, p.y + 0.3, p.z, 12, 0.3, 0.1, 0.3, 0.1);
						for (LivingEntity e : this.foes(lv, p, 1.8)) {
							this.hit(lv, e, 6);
							e.addEffect(new MobEffectInstance(MobEffects.GLOWING, 100, 0), this);
						}
						sound(lv, this, SoundEvents.FIREWORK_ROCKET_LARGE_BLAST, 1.6f, 0.9f);
					});
				}
				return true;
			}).anim(ACTION_ROAR).enragedOnly());
		}

		@Override
		protected void customServerAiStep(ServerLevel level) {
			super.customServerAiStep(level);
			if (this.illusion && --this.lifetime <= 0) {
				fx(level, ParticleTypes.END_ROD, this.getX(), this.getY() + 1.5, this.getZ(), 20, 0.4, 1.0, 0.4, 0.05);
				this.discard();
			}
		}

		@Override
		public void die(DamageSource source) {
			if (this.illusion && this.level() instanceof ServerLevel level) {                  // illusions just shatter
				fx(level, ParticleTypes.END_ROD, this.getX(), this.getY() + 1.5, this.getZ(), 25, 0.4, 1.0, 0.4, 0.08);
				sound(level, this, SoundEvents.GLASS_BREAK, 1.2f, 1.4f);
				this.discard();
				return;
			}
			super.die(source);
		}

		@Override
		protected void telegraphStart(ServerLevel level) {
			fx(level, ParticleTypes.END_ROD, this.getX(), this.getY() + 3.4, this.getZ(), 10, 0.3, 0.3, 0.3, 0.03);
			this.playSound(SoundEvents.AMETHYST_BLOCK_CHIME, 1.5f, 0.7f);
		}

		@Override
		protected ParticleOptions telegraphParticle() {
			return ParticleTypes.END_ROD;
		}

		@Override
		protected void onMeleeHit(ServerLevel level, LivingEntity target) {
			target.addEffect(new MobEffectInstance(MobEffects.GLOWING, 100, 0), this);
		}
	}
}
