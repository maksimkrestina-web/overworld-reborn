package com.overworldreborn.entity;

import java.util.ArrayDeque;
import java.util.ArrayList;
import java.util.Deque;
import java.util.Iterator;
import java.util.List;

import com.overworldreborn.registry.ModSounds;
import net.minecraft.ChatFormatting;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.network.chat.Component;
import net.minecraft.network.syncher.EntityDataAccessor;
import net.minecraft.network.syncher.EntityDataSerializers;
import net.minecraft.network.syncher.SynchedEntityData;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.util.Mth;
import net.minecraft.world.BossEvent;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntitySpawnReason;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.attributes.AttributeSupplier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.ai.goal.FloatGoal;
import net.minecraft.world.entity.ai.goal.LookAtPlayerGoal;
import net.minecraft.world.entity.ai.goal.target.HurtByTargetGoal;
import net.minecraft.world.entity.ai.goal.target.NearestAttackableTargetGoal;
import net.minecraft.world.entity.monster.Monster;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.ClipContext;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.properties.BlockStateProperties;
import net.minecraft.world.level.levelgen.Heightmap;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.HitResult;
import net.minecraft.world.phys.Vec3;
import software.bernie.geckolib.animatable.GeoEntity;
import software.bernie.geckolib.animatable.instance.AnimatableInstanceCache;
import software.bernie.geckolib.animatable.manager.AnimatableManager;
import software.bernie.geckolib.animation.AnimationController;
import software.bernie.geckolib.animation.RawAnimation;
import software.bernie.geckolib.animation.object.PlayState;
import software.bernie.geckolib.util.GeckoLibUtil;

/**
 * The Amethyst Colossus. A state-machine boss: every attack is a timed sequence that plays a GeckoLib
 * animation and acts on specific ticks. Real amethyst blocks grow out of the arena floor during the fight.
 */
public class Colossus extends RebornBoss implements GeoEntity {
	private static final EntityDataAccessor<Byte> BEAM = SynchedEntityData.defineId(Colossus.class, EntityDataSerializers.BYTE);
	private static final EntityDataAccessor<Float> BEAM_X = SynchedEntityData.defineId(Colossus.class, EntityDataSerializers.FLOAT);
	private static final EntityDataAccessor<Float> BEAM_Y = SynchedEntityData.defineId(Colossus.class, EntityDataSerializers.FLOAT);
	private static final EntityDataAccessor<Float> BEAM_Z = SynchedEntityData.defineId(Colossus.class, EntityDataSerializers.FLOAT);
	private static final EntityDataAccessor<Byte> PHASE = SynchedEntityData.defineId(Colossus.class, EntityDataSerializers.BYTE);
	private static final EntityDataAccessor<Boolean> WALKING = SynchedEntityData.defineId(Colossus.class, EntityDataSerializers.BOOLEAN);

	private static final RawAnimation IDLE = RawAnimation.begin().thenLoop("misc.idle");
	private static final RawAnimation WALK = RawAnimation.begin().thenLoop("move.walk");
	private static final RawAnimation LEGS = RawAnimation.begin().thenLoop("legs.walk");
	private static final RawAnimation DEATH = RawAnimation.begin().thenPlayAndHold("misc.death");
	private static final int PURPLE = 0xB040FF;

	private enum Attack {
		NONE(0, 0), SWEEP(25, 32), STOMP(30, 60), BARRAGE(40, 80), FAN(30, 60), WAVE(34, 75), BEAM(0, 180), DASH(15, 90), ROAR(50, 0),
		CHARGE(34, 110), SHATTER(30, 90), PHASE(50, 0);
		final int length, cooldown;

		Attack(int length, int cooldown) {
			this.length = length;
			this.cooldown = cooldown;
		}
	}

	private static final class Growth {
		final BlockPos pos;
		int delay;
		int stage;
		final boolean hurts;

		Growth(BlockPos pos, int delay, boolean hurts) {
			this.pos = pos;
			this.delay = delay;
			this.hurts = hurts;
		}
	}

	private static final Block[] STAGES = {Blocks.SMALL_AMETHYST_BUD, Blocks.MEDIUM_AMETHYST_BUD, Blocks.LARGE_AMETHYST_BUD, Blocks.AMETHYST_CLUSTER};

	private final AnimatableInstanceCache cache = GeckoLibUtil.createInstanceCache(this);
	private Attack attack = Attack.NONE;
	private int attackTick;
	private int globalCooldown = 40;
	private final int[] cooldowns = new int[Attack.values().length];
	private int closeTicks;
	private int hurtAnimCooldown;
	private Vec3 beamDir = new Vec3(0, 0, 1);
	private int beamLength;
	private final List<Growth> growths = new ArrayList<>();
	private final Deque<BlockPos> placed = new ArrayDeque<>();
	private final List<BlockPos> pylons = new ArrayList<>();
	private BlockPos center;
	private Vec3 chargeDir;
	private final java.util.Set<java.util.UUID> chargeHit = new java.util.HashSet<>();

	public Colossus(EntityType<? extends Monster> type, Level level) {
		super(type, level, BossEvent.BossBarColor.PURPLE);
	}

	public static AttributeSupplier.Builder createAttributes() {
		return Monster.createMonsterAttributes()
				.add(Attributes.MAX_HEALTH, 760)
				.add(Attributes.ATTACK_DAMAGE, 12)
				.add(Attributes.MOVEMENT_SPEED, 0.28)
				.add(Attributes.ARMOR, 16)
				.add(Attributes.ARMOR_TOUGHNESS, 8)
				.add(Attributes.KNOCKBACK_RESISTANCE, 1.0)
				.add(Attributes.FOLLOW_RANGE, 48)
				.add(Attributes.STEP_HEIGHT, 1.5);
	}

	@Override
	protected void defineSynchedData(SynchedEntityData.Builder builder) {
		super.defineSynchedData(builder);
		builder.define(BEAM, (byte) 0);
		builder.define(BEAM_X, 0f);
		builder.define(BEAM_Y, 0f);
		builder.define(BEAM_Z, 0f);
		builder.define(PHASE, (byte) 0);
		builder.define(WALKING, false);
	}

	@Override
	protected void registerGoals() {
		this.goalSelector.addGoal(0, new FloatGoal(this));
		this.goalSelector.addGoal(6, new LookAtPlayerGoal(this, Player.class, 24.0F));
		this.targetSelector.addGoal(1, new HurtByTargetGoal(this));
		this.targetSelector.addGoal(2, new NearestAttackableTargetGoal<>(this, Player.class, false));
	}

	@Override
	protected void addAbilities(List<Ability> a) {
		// this boss uses its own attack state machine
	}

	@Override
	protected boolean canUseAbilities() {
		return false;
	}

	// ------------------------------------------------------------ client accessors (renderer)
	public int beamState() {
		return this.entityData.get(BEAM);
	}

	public Vec3 beamTarget() {
		return new Vec3(this.entityData.get(BEAM_X), this.entityData.get(BEAM_Y), this.entityData.get(BEAM_Z));
	}

	/** Approximate world position of the prism hand while the arm is raised forward. */
	public Vec3 approxHand(float partialTick) {
		float yaw = Mth.lerp(partialTick, this.yBodyRotO, this.yBodyRot) * Mth.DEG_TO_RAD;
		Vec3 fwd = new Vec3(-Mth.sin(yaw), 0, Mth.cos(yaw));
		Vec3 left = new Vec3(Mth.cos(yaw), 0, Mth.sin(yaw));
		return this.getPosition(partialTick).add(0, 3.6, 0).add(fwd.scale(2.3)).add(left.scale(1.1));
	}

	/** 0 = first phase, 1 = below 50% (pillars), 2 = below 25% (frenzy). */
	public int phase() {
		return this.entityData.get(PHASE);
	}

	private float dmg(float base) {
		return base * (this.phase() == 2 ? 1.35f : this.phase() == 1 ? 1.15f : 1.0f);
	}

	// ------------------------------------------------------------ main loop
	@Override
	protected void customServerAiStep(ServerLevel level) {
		super.customServerAiStep(level);
		if (this.center == null) this.center = this.findArenaCenter(level);
		this.tickGrowths(level);
		this.tickPylons(level);
		if (this.hurtAnimCooldown > 0) this.hurtAnimCooldown--;
		this.entityData.set(WALKING, this.attack == Attack.NONE && this.getNavigation().isInProgress()
				&& this.getDeltaMovement().horizontalDistanceSqr() > 0.0004);
		if (this.phase() == 1 && this.getHealth() < this.getMaxHealth() * 0.25f && this.attack != Attack.ROAR) {
			if (this.attack != Attack.NONE) this.endAttack();
			this.entityData.set(PHASE, (byte) 2);
			this.setInvulnerableFor(50);
			this.setBarColor(BossEvent.BossBarColor.WHITE);
			this.startAttack(level, Attack.PHASE);
			Abilities.announce(level, this, Component.translatable("boss.overworld_reborn.frenzy").withStyle(ChatFormatting.DARK_PURPLE, ChatFormatting.BOLD));
		}
		for (int i = 0; i < this.cooldowns.length; i++) if (this.cooldowns[i] > 0) this.cooldowns[i]--;

		LivingEntity target = this.getTarget();
		if (this.isStaggered()) {
			if (this.attack != Attack.NONE && this.attack != Attack.ROAR) this.endAttack();
			this.getNavigation().stop();
			return;
		}
		if (this.attack != Attack.NONE) {
			this.runAttack(level, target);
			return;
		}
		if (target == null || !target.isAlive()) {
			return;
		}
		double dist = this.distanceTo(target);
		this.getLookControl().setLookAt(target, 30f, 30f);
		if (dist > 4.5) this.getNavigation().moveTo(target, this.phase() == 2 ? 1.3 : 1.0);
		else this.getNavigation().stop();
		this.closeTicks = dist < 6 ? this.closeTicks + 1 : 0;
		if (this.tickCount % 18 == 0 && this.getDeltaMovement().horizontalDistanceSqr() > 0.003) this.playSound(ModSounds.STEP, 1.5f, 0.9f);
		if (--this.globalCooldown <= 0) this.chooseAttack(level, target, dist);
	}

	private boolean ready(Attack a) {
		return this.cooldowns[a.ordinal()] <= 0;
	}

	private void chooseAttack(ServerLevel level, LivingEntity target, double dist) {
		List<Attack> pool = new ArrayList<>();
		if (dist < 5.5) {
			if (this.closeTicks > 50 && this.ready(Attack.STOMP)) addN(pool, Attack.STOMP, 6);
			if (this.ready(Attack.SWEEP)) addN(pool, Attack.SWEEP, 4);
			if (this.ready(Attack.WAVE)) addN(pool, Attack.WAVE, 1);
			if (this.ready(Attack.DASH) && this.closeTicks > 80) addN(pool, Attack.DASH, 2);
			if (this.phase() == 2 && this.ready(Attack.SHATTER)) addN(pool, Attack.SHATTER, 4);
		} else if (dist < 15) {
			if (this.phase() >= 1 && this.ready(Attack.CHARGE)) addN(pool, Attack.CHARGE, this.phase() == 2 ? 5 : 3);
			if (this.ready(Attack.BARRAGE)) addN(pool, Attack.BARRAGE, 3);
			if (this.ready(Attack.FAN)) addN(pool, Attack.FAN, 3);
			if (this.ready(Attack.WAVE)) addN(pool, Attack.WAVE, 3);
			if (this.ready(Attack.BEAM)) addN(pool, Attack.BEAM, 2);
			if (this.ready(Attack.DASH)) addN(pool, Attack.DASH, 1);
		} else {
			if (this.ready(Attack.DASH)) addN(pool, Attack.DASH, 4);
			if (this.phase() >= 1 && this.ready(Attack.CHARGE)) addN(pool, Attack.CHARGE, 3);
			if (this.ready(Attack.BEAM)) addN(pool, Attack.BEAM, 3);
			if (this.ready(Attack.BARRAGE)) addN(pool, Attack.BARRAGE, 2);
		}
		if (pool.isEmpty()) {
			this.globalCooldown = 10;
			return;
		}
		this.startAttack(level, pool.get(this.random.nextInt(pool.size())));
	}

	private static void addN(List<Attack> pool, Attack a, int n) {
		for (int i = 0; i < n; i++) pool.add(a);
	}

	private void startAttack(ServerLevel level, Attack a) {
		this.attack = a;
		this.attackTick = 0;
		this.cooldowns[a.ordinal()] = (int) (a.cooldown * (this.phase() == 2 ? 0.45f : this.phase() == 1 ? 0.65f : 1.0f));
		this.getNavigation().stop();
		switch (a) {
			case SWEEP -> this.triggerAnim("main", "sweep");
			case STOMP -> this.triggerAnim("main", "stomp");
			case BARRAGE -> this.triggerAnim("main", "barrage");
			case FAN -> this.triggerAnim("main", "fan");
			case WAVE -> this.triggerAnim("main", "slam");
			case DASH -> this.triggerAnim("main", "dash");
			case ROAR -> this.triggerAnim("main", "roar");
			case CHARGE -> {
				this.triggerAnim("main", "charge");
				this.playSound(ModSounds.ROAR, 3.0f, 1.4f);
			}
			case SHATTER -> this.triggerAnim("main", "combo");
			case PHASE -> {
				this.triggerAnim("main", "phase");
				this.playSound(ModSounds.BEAM_CHARGE, 4.0f, 0.6f);
			}
			case BEAM -> {
				this.triggerAnim("main", "beam");
				this.beamLength = this.isEnragedState() ? 100 : 70;
				LivingEntity t = this.getTarget();
				if (t != null) this.beamDir = t.getEyePosition().subtract(this.approxHand(1f)).normalize();
				this.playSound(ModSounds.BEAM_CHARGE, 3.0f, 1.0f);
			}
			default -> {
			}
		}
	}

	private void endAttack() {
		if (this.attack == Attack.BEAM) {
			this.stopTriggeredAnim("main", "beam");
			this.entityData.set(BEAM, (byte) 0);
		}
		this.attack = Attack.NONE;
		this.globalCooldown = this.phase() == 2 ? 6 : this.phase() == 1 ? 10 : 16;
	}

	private void runAttack(ServerLevel level, LivingEntity target) {
		int t = this.attackTick++;
		boolean p2 = this.isEnragedState();
		if (target != null && this.attack != Attack.DASH) this.getLookControl().setLookAt(target, 20f, 20f);
		switch (this.attack) {
			case SWEEP -> {
				if (t == 12) {
					Vec3 fwd = this.getLookAngle().multiply(1, 0, 1).normalize();
					for (Player p : level.getEntitiesOfClass(Player.class, this.getBoundingBox().inflate(4.5, 1, 4.5))) {
						Vec3 to = p.position().subtract(this.position()).multiply(1, 0, 1);
						if (to.length() < 6 && to.normalize().dot(fwd) > 0.15) {
							p.hurtServer(level, this.damageSources().mobAttack(this), this.dmg(10f));
							p.knockback(1.4, -fwd.x, -fwd.z);
						}
					}
					for (int i = -6; i <= 6; i++) {
						double a = Math.atan2(fwd.z, fwd.x) + i * 0.15;
						Abilities.fx(level, ParticleTypes.SWEEP_ATTACK, this.getX() + Math.cos(a) * 3.5, this.getY() + 1.6, this.getZ() + Math.sin(a) * 3.5, 1, 0, 0, 0, 0);
					}
					this.playSound(SoundEvents.PLAYER_ATTACK_SWEEP, 2.0f, 0.5f);
				}
			}
			case STOMP -> {
				if (t == 17) {
					this.shockwave(level, 7.5, this.dmg(8f), 2.2);
					for (int i = 0; i < 10; i++) {
						double a = i * Math.PI / 5;
						this.grow(level, BlockPos.containing(this.getX() + Math.cos(a) * 4, this.getY(), this.getZ() + Math.sin(a) * 4), i, false);
					}
					this.closeTicks = 0;
				}
			}
			case BARRAGE -> {
				if (t >= 8 && t <= 34 && t % (p2 ? 2 : 3) == 0 && target != null) {
					Vec3 hand = this.approxHand(1f);
					Vec3 dir = target.getEyePosition().subtract(hand).normalize()
							.add(this.random.nextGaussian() * 0.05, this.random.nextGaussian() * 0.03, this.random.nextGaussian() * 0.05);
					CrystalShard.fire(level, this, hand, dir, 0.85, this.dmg(4f), (t / 3) % 2 == 0 ? target : null);
					this.playSound(ModSounds.SHOOT, 2.0f, 1.4f + this.random.nextFloat() * 0.4f);
				}
			}
			case FAN -> {
				if ((t == 12 || t == 17 || (p2 && t == 22)) && target != null) {
					Vec3 hand = this.approxHand(1f);
					Vec3 dir = target.getEyePosition().subtract(hand).normalize();
					int n = p2 ? 11 : 7;
					double base = Math.atan2(dir.z, dir.x);
					for (int i = 0; i < n; i++) {
						double a = base + Math.toRadians(-40 + 80.0 * i / (n - 1));
						CrystalShard.fire(level, this, hand, new Vec3(Math.cos(a), dir.y, Math.sin(a)), 0.7, this.dmg(4f), null);
					}
					this.playSound(ModSounds.SHOOT, 3.0f, 0.9f);
				}
			}
			case WAVE -> {
				if (t == 16 && target != null) {
					this.playSound(ModSounds.SLAM, 2.0f, 0.8f);
					this.shockwave(level, 3.5, 6f, 1.2);
					Vec3 dir = target.position().subtract(this.position()).multiply(1, 0, 1).normalize();
					int lines = p2 ? 3 : 1;
					for (int l = 0; l < lines; l++) {
						double a = Math.atan2(dir.z, dir.x) + (l - (lines - 1) / 2.0) * 0.45;
						for (int i = 2; i <= 16; i++) {
							this.grow(level, BlockPos.containing(this.getX() + Math.cos(a) * i, this.getY(), this.getZ() + Math.sin(a) * i), (i - 2) * 2, true);
						}
					}
					if (p2) {
						for (int i = 0; i < 12; i++) {
							double a = i * Math.PI / 6;
							this.grow(level, BlockPos.containing(target.getX() + Math.cos(a) * 3, target.getY(), target.getZ() + Math.sin(a) * 3), 20, true);
						}
					}
				}
			}
			case BEAM -> {
				this.tickBeam(level, target, t);
				return;
			}
			case DASH -> {
				if (t == 1) this.playSound(ModSounds.DASH, 2.5f, 1.0f);
				if (t == 6) this.dash(level, target);
			}
			case CHARGE -> {
				if (t == 11 && target != null) {
					this.chargeDir = target.position().subtract(this.position()).multiply(1, 0, 1).normalize();
					this.chargeHit.clear();
				}
				if (t >= 12 && t < 30 && this.chargeDir != null) {
					this.setDeltaMovement(this.chargeDir.x * 1.05, this.getDeltaMovement().y, this.chargeDir.z * 1.05);
					this.setYRot((float) (Mth.atan2(this.chargeDir.z, this.chargeDir.x) * Mth.RAD_TO_DEG) - 90f);
					this.yBodyRot = this.getYRot();
					Abilities.fx(level, Abilities.dust(PURPLE, 2.0f), this.getX(), this.getY() + 0.4, this.getZ(), 6, 0.8, 0.2, 0.8, 0);
					if (t % 3 == 0) this.grow(level, this.blockPosition(), 2, false);
					for (Player p : level.getEntitiesOfClass(Player.class, this.getBoundingBox().inflate(0.9))) {
						if (this.chargeHit.add(p.getUUID())) {
							p.hurtServer(level, this.damageSources().mobAttack(this), this.dmg(12f));
							p.push(this.chargeDir.x * 2.6, 0.7, this.chargeDir.z * 2.6);
							p.hurtMarked = true;
							this.playSound(SoundEvents.PLAYER_ATTACK_KNOCKBACK, 2.0f, 0.5f);
						}
					}
					if (this.horizontalCollision) {          // slammed into a wall: shockwave and recover
						this.shockwave(level, 4.5, this.dmg(6f), 1.5);
						this.attackTick = 30;
					}
				}
			}
			case SHATTER -> {
				if (t == 17) {
					this.shockwave(level, 10, this.dmg(10f), 2.6);
					for (int ring = 0; ring < 2; ring++) {
						int n = 14 + ring * 6;
						for (int i = 0; i < n; i++) {
							double a = i * Math.PI * 2 / n;
							double r = 5 + ring * 3.5;
							this.grow(level, BlockPos.containing(this.getX() + Math.cos(a) * r, this.getY(), this.getZ() + Math.sin(a) * r), 4 + ring * 8, true);
						}
					}
				}
			}
			case PHASE -> {
				if (t == 34) {
					this.playSound(SoundEvents.LIGHTNING_BOLT_THUNDER, 5.0f, 0.7f);
					this.playSound(ModSounds.ROAR, 5.0f, 0.7f);
					this.shockwave(level, 11, 6f, 3.0);
					for (int i = 0; i < 6; i++) {
						double a = i * Math.PI / 3;
						var bolt = EntityType.LIGHTNING_BOLT.create(level, EntitySpawnReason.TRIGGERED);
						if (bolt != null) {
							bolt.setPos(this.getX() + Math.cos(a) * 7, this.getY(), this.getZ() + Math.sin(a) * 7);
							bolt.setVisualOnly(true);
							level.addFreshEntity(bolt);
						}
					}
					Abilities.fx(level, ParticleTypes.END_ROD, this.getX(), this.getY() + 3, this.getZ(), 150, 2.5, 2.5, 2.5, 0.4);
					Abilities.fx(level, ParticleTypes.REVERSE_PORTAL, this.getX(), this.getY() + 2, this.getZ(), 120, 3, 2, 3, 0.2);
				}
			}
			case ROAR -> {
				if (t == 10) {
					this.playSound(ModSounds.ROAR, 5.0f, 1.0f);
					this.shockwave(level, 9, 6f, 2.8);
				}
				if (t == 22) this.raisePylons(level);
			}
			default -> {
			}
		}
		if (this.attackTick >= this.attack.length) this.endAttack();
	}

	private void shockwave(ServerLevel level, double radius, float damage, double knock) {
		for (int r = 1; r <= (int) radius; r++) {
			Abilities.ring(level, this.position().add(0, 0.2, 0), r, Abilities.dust(0xE0A8FF, 1.6f), 8 + r * 4);
		}
		Abilities.fx(level, ParticleTypes.EXPLOSION, this.getX(), this.getY() + 0.5, this.getZ(), 3, 1.5, 0.2, 1.5, 0);
		for (Player p : level.getEntitiesOfClass(Player.class, this.getBoundingBox().inflate(radius, 2, radius))) {
			if (p.distanceTo(this) > radius + 1) continue;
			p.hurtServer(level, this.damageSources().mobAttack(this), damage);
			Vec3 away = p.position().subtract(this.position()).multiply(1, 0, 1).normalize();
			p.push(away.x * knock, 0.55, away.z * knock);
			p.hurtMarked = true;
		}
		this.playSound(ModSounds.SLAM, 2.5f, 0.7f);
	}

	// ------------------------------------------------------------ prism beam
	private void tickBeam(ServerLevel level, LivingEntity target, int t) {
		int charge = 30;
		this.getNavigation().stop();
		Vec3 hand = this.approxHand(1f);
		if (target != null) {
			Vec3 want = target.getEyePosition().subtract(0, 0.5, 0).subtract(hand).normalize();
			double turn = t < charge ? 0.3 : (this.isEnragedState() ? 0.075 : 0.055);   // lags behind: run sideways to dodge
			this.beamDir = this.beamDir.add(want.subtract(this.beamDir).scale(turn)).normalize();
		}
		Vec3 end = hand.add(this.beamDir.scale(32));
		var hit = level.clip(new ClipContext(hand, end, ClipContext.Block.COLLIDER, ClipContext.Fluid.NONE, this));
		if (hit.getType() != HitResult.Type.MISS) end = hit.getLocation();
		this.entityData.set(BEAM, (byte) (t < charge ? 1 : 2));
		this.entityData.set(BEAM_X, (float) end.x);
		this.entityData.set(BEAM_Y, (float) end.y);
		this.entityData.set(BEAM_Z, (float) end.z);
		if (t < charge) {
			if (t % 4 == 0) Abilities.fx(level, ParticleTypes.WITCH, hand.x, hand.y, hand.z, 6, 0.3, 0.3, 0.3, 0.02);
			if (t == charge - 1) this.playSound(SoundEvents.BEACON_ACTIVATE, 3.0f, 1.8f);
			return;
		}
		int ft = t - charge;
		if (ft % 20 == 0) this.playSound(ModSounds.BEAM_LOOP, 3.0f, 1.0f);
		double len = hand.distanceTo(end);
		if (ft % 3 == 0) {
			for (double d = 1; d < len; d += 2.5) {
				Vec3 p = hand.add(this.beamDir.scale(d));
				Abilities.fx(level, this.random.nextBoolean() ? ParticleTypes.PORTAL : ParticleTypes.END_ROD, p.x, p.y, p.z, 1, 0.15, 0.15, 0.15, 0.02);
			}
			Abilities.fx(level, ParticleTypes.END_ROD, end.x, end.y, end.z, 6, 0.3, 0.3, 0.3, 0.08);
		}
		if (ft % 5 == 0) {
			for (Player p : level.getEntitiesOfClass(Player.class, new AABB(hand, end).inflate(1.0))) {
				if (p.getBoundingBox().inflate(0.3).clip(hand, end).isPresent()) {
					p.hurtServer(level, this.damageSources().indirectMagic(this, this), this.dmg(3.5f));
					p.addEffect(new MobEffectInstance(MobEffects.SLOWNESS, 30, 1));
				}
			}
		}
		if (ft % 9 == 0 && hit.getType() == HitResult.Type.BLOCK) {      // the beam leaves crystals where it burns the floor
			this.grow(level, BlockPos.containing(end).above(), 0, false);
		}
		if (ft >= this.beamLength) this.endAttack();
	}

	// ------------------------------------------------------------ dash / teleport
	private void dash(ServerLevel level, LivingEntity target) {
		if (target == null) return;
		Vec3 from = this.position();
		for (int tries = 0; tries < 12; tries++) {
			double a = this.random.nextDouble() * Math.PI * 2, r = 7 + this.random.nextDouble() * 4;
			double x = target.getX() + Math.cos(a) * r, z = target.getZ() + Math.sin(a) * r;
			if (this.center != null && this.center.getCenter().distanceTo(new Vec3(x, this.center.getY(), z)) > 16) continue;
			int y = level.getHeight(Heightmap.Types.MOTION_BLOCKING_NO_LEAVES, Mth.floor(x), Mth.floor(z));
			if (Math.abs(y - this.getY()) > 4) continue;
			AABB box = this.getType().getDimensions().makeBoundingBox(x, y, z);
			if (!level.noCollision(this, box)) continue;
			this.teleportTo(x, y, z);
			Vec3 to = this.position();
			double total = from.distanceTo(to);
			for (double d = 0; d < total; d += 0.5) {
				Vec3 p = from.lerp(to, d / total).add(0, 2.2, 0);
				Abilities.fx(level, Abilities.dust(PURPLE, 2.2f), p.x, p.y, p.z, 2, 0.4, 0.8, 0.4, 0);
				Abilities.fx(level, ParticleTypes.REVERSE_PORTAL, p.x, p.y, p.z, 2, 0.4, 0.8, 0.4, 0.05);
			}
			this.playSound(ModSounds.DASH, 2.5f, 1.3f);
			return;
		}
	}

	// ------------------------------------------------------------ growing amethyst (real blocks)
	private void grow(ServerLevel level, BlockPos pos, int delay, boolean hurts) {
		for (int dy : new int[] {0, 1, -1}) {
			BlockPos p = pos.above(dy);
			BlockState here = level.getBlockState(p);
			if ((here.isAir() || here.canBeReplaced()) && here.getFluidState().isEmpty()
					&& level.getBlockState(p.below()).isFaceSturdy(level, p.below(), Direction.UP)) {
				this.growths.add(new Growth(p, delay, hurts));
				return;
			}
		}
	}

	private void tickGrowths(ServerLevel level) {
		Iterator<Growth> it = this.growths.iterator();
		while (it.hasNext()) {
			Growth g = it.next();
			if (g.delay > 0) {
				g.delay--;
				if (g.hurts && g.delay % 4 == 0) {      // warning: red sparks where a crystal will burst out
					Abilities.fx(level, Abilities.dust(0xFF3060, 1.2f), g.pos.getX() + 0.5, g.pos.getY() + 0.1, g.pos.getZ() + 0.5, 3, 0.25, 0, 0.25, 0);
				}
				continue;
			}
			if (this.tickCount % 2 != 0) continue;
			BlockState cur = level.getBlockState(g.pos);
			if (g.stage > 0 && !cur.is(STAGES[g.stage - 1])) {          // broken by a player: stop growing
				it.remove();
				continue;
			}
			if (g.stage == 0 && !(cur.isAir() || cur.canBeReplaced())) {
				it.remove();
				continue;
			}
			level.setBlock(g.pos, STAGES[g.stage].defaultBlockState().setValue(BlockStateProperties.FACING, Direction.UP), Block.UPDATE_ALL);
			g.stage++;
			if (g.stage == STAGES.length) {
				level.playSound(null, g.pos, ModSounds.CRYSTAL_GROW, SoundSource.HOSTILE, 1.2f, 0.8f + this.random.nextFloat() * 0.4f);
				Abilities.fx(level, ParticleTypes.END_ROD, g.pos.getX() + 0.5, g.pos.getY() + 0.8, g.pos.getZ() + 0.5, 3, 0.2, 0.3, 0.2, 0.04);
				if (g.hurts) {
					for (LivingEntity e : level.getEntitiesOfClass(LivingEntity.class, new AABB(g.pos).inflate(0.4, 1.0, 0.4), e -> !(e instanceof Monster))) {
						e.hurtServer(level, this.damageSources().mobAttack(this), this.dmg(7f));
						e.push(0, 0.75, 0);
						e.hurtMarked = true;
					}
				}
				this.placed.addLast(g.pos);
				while (this.placed.size() > 140) {
					BlockPos old = this.placed.removeFirst();
					if (level.getBlockState(old).is(Blocks.AMETHYST_CLUSTER)) level.removeBlock(old, false);
				}
				it.remove();
			}
		}
	}

	// ------------------------------------------------------------ phase two: resonance pillars the player must mine
	@Override
	protected void onEnrage(ServerLevel level) {
		super.onEnrage(level);
		this.entityData.set(PHASE, (byte) 1);
		if (this.attack != Attack.NONE) this.endAttack();
		this.startAttack(level, Attack.ROAR);
		Abilities.announce(level, this, Component.translatable("boss.overworld_reborn.pylons").withStyle(ChatFormatting.LIGHT_PURPLE));
	}

	private void raisePylons(ServerLevel level) {
		BlockPos c = this.center != null ? this.center : this.blockPosition();
		for (int i = 0; i < 4; i++) {
			double a = Math.PI / 4 + Math.PI / 2 * i;
			BlockPos base = BlockPos.containing(c.getX() + 0.5 + Math.cos(a) * 8, c.getY(), c.getZ() + 0.5 + Math.sin(a) * 8);
			if (!level.getBlockState(base).isAir()) base = base.above();
			level.setBlock(base, Blocks.AMETHYST_BLOCK.defaultBlockState(), Block.UPDATE_ALL);
			level.setBlock(base.above(), Blocks.BUDDING_AMETHYST.defaultBlockState(), Block.UPDATE_ALL);
			level.setBlock(base.above(2), Blocks.AMETHYST_CLUSTER.defaultBlockState().setValue(BlockStateProperties.FACING, Direction.UP), Block.UPDATE_ALL);
			this.pylons.add(base);
			Abilities.fx(level, ParticleTypes.END_ROD, base.getX() + 0.5, base.getY() + 1.5, base.getZ() + 0.5, 30, 0.3, 1.2, 0.3, 0.08);
		}
		this.playSound(SoundEvents.BEACON_POWER_SELECT, 4.0f, 0.5f);
	}

	private boolean pylonStanding(ServerLevel level, BlockPos p) {
		return level.getBlockState(p).is(Blocks.AMETHYST_BLOCK) || level.getBlockState(p.above()).is(Blocks.BUDDING_AMETHYST);
	}

	private void tickPylons(ServerLevel level) {
		if (this.pylons.isEmpty()) return;
		this.pylons.removeIf(p -> !this.pylonStanding(level, p));
		if (this.pylons.isEmpty()) {
			this.playSound(SoundEvents.AMETHYST_BLOCK_BREAK, 4.0f, 0.4f);
			Abilities.announce(level, this, Component.translatable("boss.overworld_reborn.shield_broken").withStyle(ChatFormatting.GOLD));
			return;
		}
		if (this.tickCount % 4 == 0) {
			for (BlockPos p : this.pylons) {
				Abilities.line(level, p.getCenter().add(0, 1.2, 0), this.position().add(0, this.getBbHeight() * 0.6, 0), Abilities.dust(PURPLE, 1.0f));
			}
		}
		if (this.tickCount % 20 == 0) this.heal(0.6f * this.pylons.size());
	}

	private BlockPos findArenaCenter(ServerLevel level) {
		BlockPos home = this.blockPosition();
		for (BlockPos p : BlockPos.betweenClosed(home.offset(-6, -3, -6), home.offset(6, 3, 6))) {
			if (level.getBlockState(p).is(Blocks.LODESTONE) || level.getBlockState(p).is(Blocks.TRIAL_SPAWNER)) return p.immutable();
		}
		return home;
	}

	// ------------------------------------------------------------ damage, hurt and death
	@Override
	public boolean hurtServer(ServerLevel level, DamageSource source, float amount) {
		if (!this.pylons.isEmpty()) {
			amount *= 0.2f;
			Abilities.fx(level, Abilities.dust(PURPLE, 1.5f), this.getX(), this.getY() + this.getBbHeight() * 0.6, this.getZ(), 12, 1.0, 1.2, 1.0, 0.05);
		}
		boolean hurt = super.hurtServer(level, source, amount);
		if (hurt && this.hurtAnimCooldown <= 0 && !this.isDeadOrDying()) {
			this.hurtAnimCooldown = 10;
			this.triggerAnim("hurt", "hurt");
			this.playSound(ModSounds.HURT, 1.6f, 0.9f + this.random.nextFloat() * 0.2f);
		}
		return hurt;
	}

	@Override
	protected void onStagger(ServerLevel level) {
		if (this.attack != Attack.NONE && this.attack != Attack.ROAR) this.endAttack();
		this.triggerAnim("main", "stagger");
	}

	@Override
	protected SoundEvent getDeathSound() {
		return ModSounds.DEATH;
	}

	@Override
	protected void tickDeath() {
		this.deathTime++;
		if (this.level() instanceof ServerLevel level) {
			if (this.deathTime == 1) this.entityData.set(BEAM, (byte) 0);
			if (this.deathTime % 4 == 0) {
				Abilities.fx(level, Abilities.dust(0xE0A8FF, 2.0f), this.getX(), this.getY() + 2.5, this.getZ(), 20, 1.2, 1.6, 1.2, 0.1);
				this.playSound(SoundEvents.AMETHYST_CLUSTER_BREAK, 2.0f, 0.5f + this.deathTime / 120f);
			}
			if (this.deathTime >= 60 && !this.isRemoved()) {
				Abilities.fx(level, ParticleTypes.END_ROD, this.getX(), this.getY() + 2.5, this.getZ(), 120, 1.5, 2.0, 1.5, 0.3);
				Abilities.fx(level, ParticleTypes.EXPLOSION_EMITTER, this.getX(), this.getY() + 2, this.getZ(), 1, 0, 0, 0, 0);
				this.playSound(SoundEvents.AMETHYST_BLOCK_BREAK, 5.0f, 0.3f);
				level.broadcastEntityEvent(this, (byte) 60);
				this.remove(Entity.RemovalReason.KILLED);
			}
		}
	}

	// ------------------------------------------------------------ GeckoLib
	@Override
	public void registerControllers(AnimatableManager.ControllerRegistrar controllers) {
		String m = "amethyst_colossus";
		RawAnimation idle = RawAnimation.begin().thenLoop(BossAnims.a(m, "idle"));
		RawAnimation walk = RawAnimation.begin().thenLoop(BossAnims.a(m, "walk"));
		RawAnimation run = RawAnimation.begin().thenLoop(BossAnims.a(m, "run"));
		RawAnimation death = RawAnimation.begin().thenPlayAndHold(BossAnims.a(m, "death"));
		RawAnimation dash = RawAnimation.begin().thenPlay(BossAnims.a(m, "dash_windup")).thenPlay(BossAnims.a(m, "dash"))
				.thenPlay(BossAnims.a(m, "dash")).thenPlay(BossAnims.a(m, "dash_end"));
		RawAnimation orbitIdle = RawAnimation.begin().thenLoop(BossAnims.a(m, "orbit_idle"));
		RawAnimation orbitFast = RawAnimation.begin().thenLoop(BossAnims.a(m, "orbit_fast"));
		controllers.add(new AnimationController<Colossus>("main", 6, test -> {
					if (this.isDeadOrDying()) return test.setAndContinue(death);
					double v = this.clientSpeed();
					if (v > 0.22) {
						test.setControllerSpeed((float) Mth.clamp(v / 0.3, 0.8, 1.6));
						return test.setAndContinue(run);
					}
					if (v > 0.015 || this.entityData.get(WALKING)) {
						test.setControllerSpeed((float) Mth.clamp(v / 0.12, 0.7, 1.8));
						return test.setAndContinue(walk);
					}
					test.setControllerSpeed(1.0f);
					return test.setAndContinue(idle);
				})
						.triggerableAnim("sweep", RawAnimation.begin().thenPlay(BossAnims.a(m, "attack_hook_r")))
						.triggerableAnim("stomp", RawAnimation.begin().thenPlay(BossAnims.a(m, "attack_stomp")))
						.triggerableAnim("slam", RawAnimation.begin().thenPlay(BossAnims.a(m, "attack_slam")))
						.triggerableAnim("barrage", RawAnimation.begin().thenPlay(BossAnims.a(m, "shard_volley")))
						.triggerableAnim("fan", RawAnimation.begin().thenPlay(BossAnims.a(m, "shoot_projectiles")))
						.triggerableAnim("beam", RawAnimation.begin().thenPlay(BossAnims.a(m, "laser")))
						.triggerableAnim("dash", dash)
						.triggerableAnim("roar", RawAnimation.begin().thenPlay(BossAnims.a(m, "roar")))
						.triggerableAnim("stagger", RawAnimation.begin().thenPlay(BossAnims.a(m, "stagger")))
						.triggerableAnim("charge", dash)
						.triggerableAnim("phase", RawAnimation.begin().thenPlay(BossAnims.a(m, "stagger")).thenPlay(BossAnims.a(m, "roar")))
						.triggerableAnim("combo", RawAnimation.begin().thenPlay(BossAnims.a(m, "attack_combo"))),
				new AnimationController<Colossus>("orbit", 10, test -> this.isDeadOrDying() ? PlayState.STOP
						: test.setAndContinue(this.entityData.get(BEAM) != 0 ? orbitFast : orbitIdle)),
				new AnimationController<Colossus>("hurt", 0, test -> PlayState.STOP)
						.triggerableAnim("hurt", RawAnimation.begin().thenPlay(BossAnims.a(m, "hurt"))));
	}

	private double smoothedSpeed;

	/** Horizontal ground speed in blocks/tick, smoothed (works on the client from interpolated positions). */
	private double clientSpeed() {
		double dx = this.getX() - this.xo, dz = this.getZ() - this.zo;
		this.smoothedSpeed = this.smoothedSpeed * 0.7 + Math.sqrt(dx * dx + dz * dz) * 0.3;
		return this.smoothedSpeed;
	}

	@Override
	public AnimatableInstanceCache getAnimatableInstanceCache() {
		return this.cache;
	}
}
