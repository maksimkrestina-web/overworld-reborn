package com.overworldreborn.entity;

import java.util.ArrayList;
import java.util.Iterator;
import java.util.List;

import com.overworldreborn.registry.ModEntities;
import net.minecraft.ChatFormatting;
import net.minecraft.core.BlockPos;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.util.Mth;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.EntitySpawnReason;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.attributes.AttributeSupplier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.monster.Monster;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.ClipContext;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.levelgen.Heightmap;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.HitResult;
import net.minecraft.world.phys.Vec3;
import net.minecraft.world.BossEvent;

/**
 * The Amethyst Colossus — the one great boss of the mod.
 * Crystal bullets, a sweeping prism laser, shard novas, spike eruptions, and in phase two
 * resonance pylons that shield and heal it until the player breaks them.
 */
public class Colossus extends RebornBoss {
	private static final int AMETHYST = 0xC88BFF;
	private static final int LASER = 0xF0B8FF;

	private static final class Bullet {
		Vec3 pos;
		final Vec3 vel;
		int life;

		Bullet(Vec3 pos, Vec3 vel) {
			this.pos = pos;
			this.vel = vel;
			this.life = 70;
		}
	}

	private final List<Bullet> bullets = new ArrayList<>();
	private final List<CrystalPylon> pylons = new ArrayList<>();
	private int burstLeft, burstTimer;
	private int laserCharge, laserTicks;
	private Vec3 laserDir = new Vec3(0, 0, 1);
	private final List<Vec3> spikes = new ArrayList<>();
	private int spikeTimer;
	private Vec3 home;

	public Colossus(EntityType<? extends Monster> type, Level level) {
		super(type, level, BossEvent.BossBarColor.PURPLE);
	}

	public static AttributeSupplier.Builder createAttributes() {
		return Monster.createMonsterAttributes()
				.add(Attributes.MAX_HEALTH, 320)
				.add(Attributes.ATTACK_DAMAGE, 9)
				.add(Attributes.MOVEMENT_SPEED, 0.22)
				.add(Attributes.ARMOR, 10)
				.add(Attributes.KNOCKBACK_RESISTANCE, 1.0)
				.add(Attributes.FOLLOW_RANGE, 40)
				.add(Attributes.STEP_HEIGHT, 1.5);
	}

	@Override
	protected void addAbilities(List<Ability> a) {
		a.add(Ability.of(70, 4, 26, (self, t, lvl) -> ((Colossus) self).startBurst(this.isEnragedState() ? 14 : 8)).anim(ACTION_CAST));
		a.add(Ability.of(220, 5, 28, (self, t, lvl) -> ((Colossus) self).startLaser(t)).anim(ACTION_CAST).delay(100));
		a.add(Ability.of(140, 0, 12, (self, t, lvl) -> ((Colossus) self).nova(lvl, this.isEnragedState() ? 24 : 16)).anim(ACTION_ROAR));
		a.add(Ability.of(160, 0, 22, (self, t, lvl) -> ((Colossus) self).startSpikes(t)).anim(ACTION_SLAM).noSight());
		a.add(Ability.of(90, 0, 5.5, Abilities.slam(5.0, 11, 1.4, Abilities.dust(AMETHYST, 2.0f), MobEffects.SLOWNESS)).anim(ACTION_SLAM));
	}

	@Override
	protected int windupTicks() {
		return 16;
	}

	// ------------------------------------------------------------ crystal bullets
	private boolean startBurst(int n) {
		this.burstLeft = n;
		this.burstTimer = 0;
		return true;
	}

	private void fireBullet(ServerLevel level, Vec3 dir, double speed) {
		Vec3 from = this.position().add(0, this.getBbHeight() * 0.72, 0).add(dir.scale(1.6));
		this.bullets.add(new Bullet(from, dir.normalize().scale(speed)));
		level.sendParticles(ParticleTypes.END_ROD, from.x, from.y, from.z, 3, 0.1, 0.1, 0.1, 0.02);
	}

	private boolean nova(ServerLevel level, int n) {
		for (int i = 0; i < n; i++) {
			double a = Math.PI * 2 * i / n + this.tickCount * 0.1;
			this.fireBullet(level, new Vec3(Math.cos(a), -0.05, Math.sin(a)), 0.55);
		}
		Abilities.sound(level, this, SoundEvents.AMETHYST_BLOCK_RESONATE, 3.0f, 0.6f);
		return true;
	}

	private void tickBullets(ServerLevel level) {
		Iterator<Bullet> it = this.bullets.iterator();
		while (it.hasNext()) {
			Bullet b = it.next();
			boolean dead = --b.life <= 0;
			for (int s = 0; s < 2 && !dead; s++) {
				b.pos = b.pos.add(b.vel.scale(0.5));
				BlockPos bp = BlockPos.containing(b.pos);
				if (!level.getBlockState(bp).getCollisionShape(level, bp).isEmpty()) {
					level.sendParticles(Abilities.dust(AMETHYST, 1.2f), b.pos.x, b.pos.y, b.pos.z, 6, 0.15, 0.15, 0.15, 0.05);
					dead = true;
					break;
				}
				for (Player p : level.getEntitiesOfClass(Player.class, new AABB(b.pos, b.pos).inflate(0.45))) {
					if (p.isAlive() && !p.isSpectator()) {
						p.hurtServer(level, this.damageSources().mobAttack(this), this.isEnragedState() ? 5.0f : 4.0f);
						p.push(b.vel.x * 0.4, 0.15, b.vel.z * 0.4);
						level.sendParticles(Abilities.dust(AMETHYST, 1.6f), b.pos.x, b.pos.y, b.pos.z, 10, 0.2, 0.2, 0.2, 0.1);
						Abilities.sound(level, this, SoundEvents.AMETHYST_CLUSTER_BREAK, 1.0f, 1.4f);
						dead = true;
						break;
					}
				}
			}
			if (dead) {
				it.remove();
			} else {
				level.sendParticles(Abilities.dust(AMETHYST, 1.7f), b.pos.x, b.pos.y, b.pos.z, 2, 0.04, 0.04, 0.04, 0);
				if (b.life % 2 == 0) level.sendParticles(ParticleTypes.END_ROD, b.pos.x, b.pos.y, b.pos.z, 1, 0, 0, 0, 0);
			}
		}
	}

	// ------------------------------------------------------------ prism laser
	private boolean startLaser(LivingEntity target) {
		this.laserCharge = 30;
		this.laserTicks = this.isEnragedState() ? 70 : 50;
		this.laserDir = target.getEyePosition().subtract(this.eye()).normalize();
		return true;
	}

	private Vec3 eye() {
		return this.position().add(0, this.getBbHeight() * 0.82, 0);
	}

	private void tickLaser(ServerLevel level, LivingEntity target) {
		if (this.laserCharge <= 0 && this.laserTicks <= 0) return;
		this.getNavigation().stop();
		if (target != null) {
			Vec3 want = target.getEyePosition().subtract(0, 0.4, 0).subtract(this.eye()).normalize();
			double turn = this.laserCharge > 0 ? 0.25 : (this.isEnragedState() ? 0.07 : 0.05);   // lags behind: run sideways to dodge
			this.laserDir = this.laserDir.add(want.subtract(this.laserDir).scale(turn)).normalize();
			this.getLookControl().setLookAt(target);
		}
		Vec3 from = this.eye().add(this.laserDir.scale(1.5));
		Vec3 to = from.add(this.laserDir.scale(30));
		var hit = level.clip(new ClipContext(from, to, ClipContext.Block.COLLIDER, ClipContext.Fluid.NONE, this));
		if (hit.getType() != HitResult.Type.MISS) to = hit.getLocation();
		double len = from.distanceTo(to);
		if (this.laserCharge > 0) {
			this.laserCharge--;
			if (this.laserCharge % 3 == 0) {
				for (double d = 0; d < len; d += 1.2) {
					Vec3 p = from.add(this.laserDir.scale(d));
					level.sendParticles(Abilities.dust(0xFF4060, 0.7f), p.x, p.y, p.z, 1, 0, 0, 0, 0);
				}
			}
			if (this.laserCharge == 0) Abilities.sound(level, this, SoundEvents.BEACON_ACTIVATE, 3.0f, 1.8f);
			return;
		}
		this.laserTicks--;
		for (double d = 0; d < len; d += 0.45) {
			Vec3 p = from.add(this.laserDir.scale(d));
			level.sendParticles(Abilities.dust(LASER, 1.9f), p.x, p.y, p.z, 1, 0.02, 0.02, 0.02, 0);
		}
		level.sendParticles(ParticleTypes.END_ROD, to.x, to.y, to.z, 4, 0.2, 0.2, 0.2, 0.05);
		if (this.laserTicks % 10 == 0) Abilities.sound(level, this, SoundEvents.BEACON_AMBIENT, 2.0f, 2.0f);
		if (this.laserTicks % 5 == 0) {
			AABB area = new AABB(from, to).inflate(1.0);
			for (Player p : level.getEntitiesOfClass(Player.class, area)) {
				if (p.getBoundingBox().inflate(0.25).clip(from, to).isPresent()) {
					p.hurtServer(level, this.damageSources().indirectMagic(this, this), 3.0f);
					p.addEffect(new MobEffectInstance(MobEffects.SLOWNESS, 30, 1));
				}
			}
		}
	}

	// ------------------------------------------------------------ spike eruption
	private boolean startSpikes(LivingEntity target) {
		this.spikes.clear();
		this.spikes.add(target.position());
		for (int i = 0; i < (this.isEnragedState() ? 5 : 3); i++) {
			this.spikes.add(target.position().add(this.random.nextGaussian() * 4, 0, this.random.nextGaussian() * 4));
		}
		this.spikeTimer = 24;
		return true;
	}

	private void tickSpikes(ServerLevel level) {
		if (this.spikeTimer <= 0) return;
		this.spikeTimer--;
		for (Vec3 c : this.spikes) {
			if (this.spikeTimer % 3 == 0) Abilities.ring(level, c.add(0, 0.1, 0), 1.8, Abilities.dust(0xFF3030, 1.2f), 14);
			if (this.spikeTimer == 0) {
				for (int k = 0; k < 14; k++) {
					level.sendParticles(Abilities.dust(AMETHYST, 2.2f), c.x + this.random.nextGaussian() * 0.6, c.y + this.random.nextDouble() * 3,
							c.z + this.random.nextGaussian() * 0.6, 1, 0, 0.1, 0, 0);
				}
				level.sendParticles(ParticleTypes.END_ROD, c.x, c.y + 1, c.z, 10, 0.3, 1.0, 0.3, 0.05);
				for (Player p : level.getEntitiesOfClass(Player.class, new AABB(c, c).inflate(1.8, 2.5, 1.8))) {
					p.hurtServer(level, this.damageSources().mobAttack(this), 7.0f);
					p.push(0, 0.9, 0);
				}
			}
		}
		if (this.spikeTimer == 0) Abilities.sound(level, this, SoundEvents.AMETHYST_BLOCK_BREAK, 3.0f, 0.5f);
	}

	// ------------------------------------------------------------ resonance pylons (phase two)
	@Override
	protected void onEnrage(ServerLevel level) {
		super.onEnrage(level);
		Vec3 c = this.home != null ? this.home : this.position();
		for (int i = 0; i < 4; i++) {
			double a = Math.PI / 4 + Math.PI / 2 * i;
			int x = Mth.floor(c.x + Math.cos(a) * 8), z = Mth.floor(c.z + Math.sin(a) * 8);
			int y = level.getHeight(Heightmap.Types.MOTION_BLOCKING_NO_LEAVES, x, z);
			CrystalPylon p = ModEntities.CRYSTAL_PYLON.create(level, EntitySpawnReason.MOB_SUMMONED);
			if (p == null) continue;
			p.setPos(x + 0.5, y, z + 0.5);
			level.addFreshEntity(p);
			this.pylons.add(p);
			level.sendParticles(ParticleTypes.END_ROD, x + 0.5, y + 1, z + 0.5, 30, 0.3, 1.2, 0.3, 0.08);
		}
		Abilities.announce(level, this, Component.translatable("boss.overworld_reborn.pylons").withStyle(ChatFormatting.LIGHT_PURPLE));
		Abilities.sound(level, this, SoundEvents.BEACON_POWER_SELECT, 4.0f, 0.5f);
	}

	private boolean shielded() {
		this.pylons.removeIf(p -> !p.isAlive());
		return !this.pylons.isEmpty();
	}

	@Override
	public boolean hurtServer(ServerLevel level, DamageSource source, float amount) {
		if (this.shielded()) {
			amount *= 0.2f;
			level.sendParticles(Abilities.dust(AMETHYST, 1.5f), this.getX(), this.getY() + this.getBbHeight() * 0.6, this.getZ(), 12, 1.0, 1.2, 1.0, 0.05);
		}
		return super.hurtServer(level, source, amount);
	}

	// ------------------------------------------------------------ tick
	@Override
	protected void customServerAiStep(ServerLevel level) {
		if (this.home == null) this.home = this.position();
		super.customServerAiStep(level);
		LivingEntity target = this.getTarget();
		if (this.burstLeft > 0 && --this.burstTimer <= 0 && target != null) {
			this.burstTimer = 3;
			this.burstLeft--;
			Vec3 d = target.getEyePosition().subtract(0, 0.3, 0).subtract(this.position().add(0, this.getBbHeight() * 0.72, 0)).normalize();
			d = d.add(this.random.nextGaussian() * 0.06, this.random.nextGaussian() * 0.04, this.random.nextGaussian() * 0.06);
			this.fireBullet(level, d, 0.95);
			Abilities.sound(level, this, SoundEvents.AMETHYST_BLOCK_CHIME, 2.0f, 1.6f + this.random.nextFloat() * 0.3f);
		}
		this.tickBullets(level);
		this.tickLaser(level, target);
		this.tickSpikes(level);
		if (this.shielded() && this.tickCount % 4 == 0) {
			for (CrystalPylon p : this.pylons) {
				Abilities.line(level, p.position().add(0, 1.6, 0), this.position().add(0, this.getBbHeight() * 0.6, 0), Abilities.dust(AMETHYST, 1.0f));
			}
			if (this.tickCount % 20 == 0) this.heal(0.6f * this.pylons.size());
		}
	}

	@Override
	protected boolean canUseAbilities() {
		return super.canUseAbilities() && this.laserCharge <= 0 && this.laserTicks <= 0 && this.burstLeft <= 0;
	}

	@Override
	public void remove(RemovalReason reason) {
		for (CrystalPylon p : this.pylons) p.discard();
		super.remove(reason);
	}
}
