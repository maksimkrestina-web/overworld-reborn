package com.overworldreborn.entity;

import java.util.ArrayList;
import java.util.HashSet;
import java.util.Iterator;
import java.util.List;
import java.util.Set;
import java.util.UUID;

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
import net.minecraft.world.level.storage.ValueInput;
import net.minecraft.world.level.storage.ValueOutput;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.HitResult;
import net.minecraft.world.phys.Vec3;
import software.bernie.geckolib.animatable.GeoEntity;
import software.bernie.geckolib.animatable.instance.AnimatableInstanceCache;
import software.bernie.geckolib.animatable.manager.AnimatableManager;
import software.bernie.geckolib.animation.AnimationController;
import software.bernie.geckolib.animation.RawAnimation;
import software.bernie.geckolib.animation.object.LoopType;
import software.bernie.geckolib.animation.object.PlayState;
import software.bernie.geckolib.util.GeckoLibUtil;

/**
 * The Amethyst Colossus. A state-machine boss: every attack is a timed sequence that plays a GeckoLib
 * animation and acts on specific ticks. Its crystals are real blocks that shatter again after a few seconds.
 *
 * The body animation is chosen by the server and synced as entity data ({@link Action}); the client's
 * controller just plays it. (GeckoLib's triggered animations are not used for the body: a finished trigger
 * keeps the controller locked, which left the legs frozen.)
 */
public class Colossus extends RebornBoss implements GeoEntity {
	private static final EntityDataAccessor<Byte> BEAM = SynchedEntityData.defineId(Colossus.class, EntityDataSerializers.BYTE);
	private static final EntityDataAccessor<Float> BEAM_PITCH = SynchedEntityData.defineId(Colossus.class, EntityDataSerializers.FLOAT);
	private static final EntityDataAccessor<Float> BEAM_LENGTH = SynchedEntityData.defineId(Colossus.class, EntityDataSerializers.FLOAT);
	private static final EntityDataAccessor<Float> BEAM_LENGTH_2 = SynchedEntityData.defineId(Colossus.class, EntityDataSerializers.FLOAT);
	private static final EntityDataAccessor<Boolean> AIMING = SynchedEntityData.defineId(Colossus.class, EntityDataSerializers.BOOLEAN);
	private static final EntityDataAccessor<Float> AIM_YAW = SynchedEntityData.defineId(Colossus.class, EntityDataSerializers.FLOAT);
	private static final EntityDataAccessor<Byte> PHASE = SynchedEntityData.defineId(Colossus.class, EntityDataSerializers.BYTE);
	private static final EntityDataAccessor<Boolean> WALKING = SynchedEntityData.defineId(Colossus.class, EntityDataSerializers.BOOLEAN);
	private static final EntityDataAccessor<Byte> ACTION = SynchedEntityData.defineId(Colossus.class, EntityDataSerializers.BYTE);
	private static final EntityDataAccessor<Integer> ACTION_SEQ = SynchedEntityData.defineId(Colossus.class, EntityDataSerializers.INT);

	public static final int BEAM_OFF = 0, BEAM_AIM = 1, BEAM_FIRE = 2, BEAM_TWIN = 3, BEAM_TWIN_AIM = 4;
	/** Half angle between the two beams of the twin sweep, degrees. */
	public static final float TWIN_SPREAD = 32f;
	/** Where the open chest core is, above the feet and in front of the body (the muzzle_core bone while casting). */
	private static final double CORE_UP = 2.8, CORE_FORWARD = 0.85;
	private static final double BEAM_RANGE = 32;
	private static final float SPIN_PITCH = 11.3f;          // the sweeping beam meets the floor about 14 blocks out
	/** Transition length of the body controller. Every animation stage starts this many ticks late on screen. */
	private static final int BLEND = 6;
	private static final int BEAM_CHARGE_END = BLEND + 48, BEAM_FIRE_END = BLEND + 96;   // laser_start / laser_end
	private static final int LEAP_START = BLEND + 11, LEAP_LAND = BLEND + 32;
	private static final int METEOR_FALL = 24;
	private static final String MODEL = "amethyst_colossus";
	private static final int PURPLE = 0xB040FF, PALE = 0xE0A8FF, DANGER = 0xFF3060;

	/** Body animations with their on-screen length in ticks. */
	private enum Action {
		NONE, SWEEP("attack_hook_r", 26), SWEEP_TWICE("attack_hook_r", 26, "attack_hook_l", 26), STOMP("attack_stomp", 34),
		SLAM("attack_slam", 54), VOLLEY("shard_volley", 64), FISTS("shoot_projectiles", 58), LASER("laser", 132),
		WINDUP("dash_windup", 18), CHARGE("dash_windup", 18, "dash", 10, "dash_end", 20), ROAR("roar", 68),
		STAGGER("stagger", 30), PHASE("stagger", 30, "roar", 68), COMBO("attack_combo", 97), LEAP("leap_slam", 52),
		SKYFALL("skyfall", 70), VORTEX("vortex", 80), PRISON("prison", 60);

		final RawAnimation animation;
		final int ticks;

		Action(Object... stages) {
			RawAnimation raw = RawAnimation.begin();
			int total = 0;
			for (int i = 0; i < stages.length; i += 2) {
				boolean last = i + 2 >= stages.length;
				raw = raw.then(BossAnims.a(MODEL, (String) stages[i]), last ? LoopType.HOLD_ON_LAST_FRAME : LoopType.PLAY_ONCE);
				total += BLEND + (Integer) stages[i + 1];
			}
			this.animation = raw;
			this.ticks = total;
		}
	}

	private enum Attack {
		NONE(0), SWEEP(50), STOMP(90), BARRAGE(120), FAN(110), WAVE(130), BEAM(260), BLINK(140), ROAR(0), CHARGE(170),
		SHATTER(200), PHASE(0), LEAP(150), METEOR(260), VORTEX(280), PRISON(300), SPIN(360);

		final int cooldown;

		Attack(int cooldown) {
			this.cooldown = cooldown;
		}
	}

	/** An expanding ring of force along the floor; jump over it. */
	private static final class Wave {
		final Vec3 center;
		final Set<UUID> hit = new HashSet<>();
		int delay;
		double radius = 1.5;

		Wave(Vec3 center, int delay) {
			this.center = center;
			this.delay = delay;
		}
	}

	private static final class Meteor {
		final Vec3 at;
		int ticks = METEOR_FALL;

		Meteor(Vec3 at) {
			this.at = at;
		}
	}

	private final AnimatableInstanceCache cache = GeckoLibUtil.createInstanceCache(this);
	private final List<BlockPos> pylons = new ArrayList<>();
	private final ColossusCrystals crystals = new ColossusCrystals(this.pylons);
	private final List<Wave> waves = new ArrayList<>();
	private final List<Meteor> meteors = new ArrayList<>();
	private final int[] cooldowns = new int[Attack.values().length];
	private final Set<UUID> chargeHit = new HashSet<>();
	private Attack attack = Attack.NONE;
	private Attack lastAttack = Attack.NONE;
	private int attackTick;
	private int attackLength;
	private int globalCooldown = 40;
	private int closeTicks;
	private int hurtAnimCooldown;
	private int staggerAnimTicks;
	private boolean pylonsPending;
	private BlockPos center;
	private Vec3 chargeDir;
	private Vec3 leapFrom;
	private Vec3 leapTo;
	private BlockPos cage;
	private float spinStart;
	private float spinDirection = 1;

	// client only: smoothing for the renderer
	private float beamYaw, beamYawO, beamPitch, beamPitchO, beamLen, beamLenO, beamLen2, beamLen2O;
	private boolean beamSeen;
	private double smoothedSpeed;
	private int seenSequence;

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
		builder.define(BEAM_PITCH, 0f);
		builder.define(BEAM_LENGTH, 0f);
		builder.define(BEAM_LENGTH_2, 0f);
		builder.define(AIMING, false);
		builder.define(AIM_YAW, 0f);
		builder.define(PHASE, (byte) 0);
		builder.define(WALKING, false);
		builder.define(ACTION, (byte) 0);
		builder.define(ACTION_SEQ, 0);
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

	// ------------------------------------------------------------ aiming
	private static Vec3 forward(float yaw) {
		float r = yaw * Mth.DEG_TO_RAD;
		return new Vec3(-Mth.sin(r), 0, Mth.cos(r));
	}

	private static Vec3 leftOf(float yaw) {
		float r = yaw * Mth.DEG_TO_RAD;
		return new Vec3(Mth.cos(r), 0, Mth.sin(r));
	}

	/** Offset of the chest core from the feet when the body faces {@code yaw}. */
	public static Vec3 coreOffset(float yaw) {
		return forward(yaw).scale(CORE_FORWARD).add(0, CORE_UP, 0);
	}

	private float aimYaw() {
		return this.entityData.get(AIMING) ? this.entityData.get(AIM_YAW) : this.yBodyRot;
	}

	private float yawTo(Vec3 p) {
		return (float) (Mth.atan2(p.z - this.getZ(), p.x - this.getX()) * Mth.RAD_TO_DEG) - 90f;
	}

	/** Turns the whole body, not just the head, so that attacks leave from where they are drawn. */
	private void aimAt(float yaw) {
		yaw = Mth.wrapDegrees(yaw);
		this.entityData.set(AIM_YAW, yaw);
		this.entityData.set(AIMING, true);
		this.setYRot(yaw);
		this.yBodyRot = yaw;
		this.yHeadRot = yaw;
	}

	private void turnTowards(LivingEntity target, float maxStep) {
		if (target != null) this.aimAt(Mth.approachDegrees(this.aimYaw(), this.yawTo(target.position()), maxStep));
	}

	// ------------------------------------------------------------ client accessors (renderer)
	public int beamState() {
		return this.entityData.get(BEAM);
	}

	public float beamYaw(float partialTick) {
		return Mth.rotLerp(partialTick, this.beamYawO, this.beamYaw);
	}

	public float beamPitch(float partialTick) {
		return Mth.lerp(partialTick, this.beamPitchO, this.beamPitch);
	}

	public float beamLength(float partialTick, boolean second) {
		return second ? Mth.lerp(partialTick, this.beamLen2O, this.beamLen2) : Mth.lerp(partialTick, this.beamLenO, this.beamLen);
	}

	/** 0 = first phase, 1 = below 50% (pillars), 2 = below 25% (frenzy). */
	public int phase() {
		return this.entityData.get(PHASE);
	}

	@Override
	public void tick() {
		super.tick();
		if (this.entityData.get(AIMING) && !this.isDeadOrDying()) {
			float yaw = this.entityData.get(AIM_YAW);
			this.setYRot(yaw);
			this.yBodyRot = yaw;
			this.yHeadRot = yaw;
			this.yBodyRotO = yaw - Mth.wrapDegrees(yaw - this.yBodyRotO);
			this.yHeadRotO = yaw - Mth.wrapDegrees(yaw - this.yHeadRotO);
		}
		if (this.level().isClientSide()) this.tickClient();
	}

	private void tickClient() {
		double dx = this.getX() - this.xo, dz = this.getZ() - this.zo;
		this.smoothedSpeed = this.smoothedSpeed * 0.5 + Math.sqrt(dx * dx + dz * dz) * 0.5;
		boolean beam = this.beamState() != BEAM_OFF;
		this.beamYawO = this.beamYaw;
		this.beamPitchO = this.beamPitch;
		this.beamLenO = this.beamLen;
		this.beamLen2O = this.beamLen2;
		this.beamYaw = this.entityData.get(AIM_YAW);
		this.beamPitch = this.entityData.get(BEAM_PITCH);
		this.beamLen = this.entityData.get(BEAM_LENGTH);
		this.beamLen2 = this.entityData.get(BEAM_LENGTH_2);
		if (beam && !this.beamSeen) {      // first tick of a beam: nothing to interpolate from
			this.beamYawO = this.beamYaw;
			this.beamPitchO = this.beamPitch;
			this.beamLenO = this.beamLen;
			this.beamLen2O = this.beamLen2;
		}
		this.beamSeen = beam;
	}

	private void play(Action action) {
		this.entityData.set(ACTION, (byte) action.ordinal());
		this.entityData.set(ACTION_SEQ, this.entityData.get(ACTION_SEQ) + 1);
	}

	private float dmg(float base) {
		return base * (this.phase() == 2 ? 1.35f : this.phase() == 1 ? 1.15f : 1.0f);
	}

	// ------------------------------------------------------------ who gets hit
	/** Players, plus whatever else the boss is fighting. */
	private boolean isVictim(Entity e) {
		if (e == this || !e.isAlive()) return false;
		if (e instanceof Player p) return !p.isSpectator() && !p.isCreative();
		return e == this.getTarget();
	}

	private List<LivingEntity> victims(ServerLevel level, AABB box) {
		return level.getEntitiesOfClass(LivingEntity.class, box, this::isVictim);
	}

	private void strike(ServerLevel level, LivingEntity e, float damage) {
		e.hurtServer(level, this.damageSources().mobAttack(this), damage);
	}

	private static void shove(LivingEntity e, double x, double y, double z) {
		e.push(x, y, z);
		e.hurtMarked = true;
	}

	private static Vec3 flatDirection(Vec3 from, Vec3 to) {
		return to.subtract(from).multiply(1, 0, 1).normalize();
	}

	private void ring(ServerLevel level, Vec3 c, double radius, int color, float size) {
		int points = Math.max(10, (int) (radius * 4.5));
		for (int i = 0; i < points; i++) {
			double a = Math.PI * 2 * i / points;
			Abilities.fx(level, Abilities.dust(color, size), c.x + Math.cos(a) * radius, c.y + 0.15, c.z + Math.sin(a) * radius, 1, 0.05, 0.02, 0.05, 0);
		}
	}

	private void crystal(ServerLevel level, double x, double y, double z, int delay, float damage, int life) {
		this.crystals.grow(level, BlockPos.containing(x, y, z), delay, damage, life, this.getBoundingBox().inflate(0.3, 0, 0.3));
	}

	private void crystalRing(ServerLevel level, Vec3 c, double radius, int count, int delay, float damage, int life) {
		for (int i = 0; i < count; i++) {
			double a = i * Math.PI * 2 / count;
			this.crystal(level, c.x + Math.cos(a) * radius, c.y, c.z + Math.sin(a) * radius, delay, damage, life);
		}
	}

	// ------------------------------------------------------------ main loop
	@Override
	protected void customServerAiStep(ServerLevel level) {
		super.customServerAiStep(level);
		if (this.center == null) this.center = this.findArenaCenter(level);
		boolean charging = this.attack == Attack.CHARGE && this.attackTick > BLEND * 4;
		this.crystals.tick(level, this.getBoundingBox().inflate(charging ? 1.2 : 0.3, 0, charging ? 1.2 : 0.3), this.tickCount, (box, damage) -> {
			for (LivingEntity e : this.victims(level, box)) {
				this.strike(level, e, damage);
				shove(e, 0, 0.75, 0);
			}
		});
		this.tickWaves(level);
		this.tickMeteors(level);
		this.tickPylons(level);
		if (this.hurtAnimCooldown > 0) this.hurtAnimCooldown--;
		if (this.staggerAnimTicks > 0 && --this.staggerAnimTicks == 0 && this.attack == Attack.NONE) this.play(Action.NONE);
		this.entityData.set(WALKING, this.attack == Attack.NONE && this.getNavigation().isInProgress()
				&& this.getDeltaMovement().horizontalDistanceSqr() > 0.0004);
		for (int i = 0; i < this.cooldowns.length; i++) if (this.cooldowns[i] > 0) this.cooldowns[i]--;

		if (this.phase() == 1 && !this.pylonsPending && this.getHealth() < this.getMaxHealth() * 0.25f && this.interruptible()) {
			if (this.attack != Attack.NONE) this.endAttack();
			this.entityData.set(PHASE, (byte) 2);
			this.setInvulnerableFor(Action.PHASE.ticks);
			this.setBarColor(BossEvent.BossBarColor.WHITE);
			this.startAttack(level, Attack.PHASE);
			Abilities.announce(level, this, Component.translatable("boss.overworld_reborn.frenzy").withStyle(ChatFormatting.DARK_PURPLE, ChatFormatting.BOLD));
		}

		LivingEntity target = this.getTarget();
		if (target != null && !target.isAlive()) target = null;
		if (this.isStaggered() && this.interruptible()) {
			if (this.attack != Attack.NONE) this.endAttack();
			this.getNavigation().stop();
			return;
		}
		if (this.attack != Attack.NONE) {
			this.getNavigation().stop();
			this.runAttack(level, target);
			return;
		}
		if (this.pylonsPending) {
			this.startAttack(level, Attack.ROAR);
			return;
		}
		if (target == null) return;
		double dist = this.distanceTo(target);
		this.getLookControl().setLookAt(target, 30f, 30f);
		if (dist > 4.5) this.getNavigation().moveTo(target, this.phase() == 2 ? 1.3 : 1.0);
		else this.getNavigation().stop();
		this.closeTicks = dist < 6 ? this.closeTicks + 1 : 0;
		if (this.tickCount % 18 == 0 && this.getDeltaMovement().horizontalDistanceSqr() > 0.003) this.playSound(ModSounds.STEP, 1.5f, 0.9f);
		if (--this.globalCooldown <= 0) this.chooseAttack(level, target, dist);
	}

	/** Roars, the frenzy transition and a jump in mid-air cannot be cut short. */
	private boolean interruptible() {
		return this.attack != Attack.ROAR && this.attack != Attack.PHASE
				&& !(this.attack == Attack.LEAP && this.attackTick > LEAP_START && this.attackTick <= LEAP_LAND);
	}

	private void offer(List<Attack> pool, Attack a, int weight) {
		if (this.cooldowns[a.ordinal()] > 0) return;
		for (int i = 0; i < weight; i++) pool.add(a);
	}

	private void chooseAttack(ServerLevel level, LivingEntity target, double dist) {
		List<Attack> pool = new ArrayList<>();
		int phase = this.phase();
		if (dist < 5.5) {
			this.offer(pool, Attack.STOMP, this.closeTicks > 50 ? 6 : 3);
			this.offer(pool, Attack.SWEEP, 5);
			this.offer(pool, Attack.WAVE, 1);
			this.offer(pool, Attack.LEAP, 1);
			this.offer(pool, Attack.VORTEX, 2);
			this.offer(pool, Attack.PRISON, 1);
			if (this.closeTicks > 80) this.offer(pool, Attack.BLINK, 2);
			if (phase == 2) this.offer(pool, Attack.SHATTER, 5);
			if (phase >= 1) this.offer(pool, Attack.SPIN, 2);
		} else if (dist < 15) {
			if (phase >= 1) this.offer(pool, Attack.CHARGE, phase == 2 ? 5 : 3);
			if (phase >= 1) this.offer(pool, Attack.SPIN, 4);
			this.offer(pool, Attack.BARRAGE, 3);
			this.offer(pool, Attack.FAN, 3);
			this.offer(pool, Attack.WAVE, 3);
			this.offer(pool, Attack.BEAM, 3);
			this.offer(pool, Attack.BLINK, 1);
			this.offer(pool, Attack.LEAP, 4);
			this.offer(pool, Attack.METEOR, 4);
			this.offer(pool, Attack.VORTEX, 4);
			this.offer(pool, Attack.PRISON, 3);
		} else {
			this.offer(pool, Attack.BLINK, 4);
			this.offer(pool, Attack.LEAP, 5);
			if (phase >= 1) this.offer(pool, Attack.CHARGE, 3);
			this.offer(pool, Attack.BEAM, 3);
			this.offer(pool, Attack.BARRAGE, 2);
			this.offer(pool, Attack.METEOR, 4);
		}
		if (pool.stream().anyMatch(a -> a != this.lastAttack)) pool.removeIf(a -> a == this.lastAttack);
		if (pool.isEmpty()) {
			this.globalCooldown = 10;
			return;
		}
		this.startAttack(level, pool.get(this.random.nextInt(pool.size())));
	}

	private void startAttack(ServerLevel level, Attack a) {
		this.attack = a;
		this.lastAttack = a;
		this.attackTick = 0;
		this.staggerAnimTicks = 0;
		this.entityData.set(BEAM, (byte) BEAM_OFF);
		this.leapTo = null;
		this.cage = null;
		this.chargeDir = null;
		this.cooldowns[a.ordinal()] = (int) (a.cooldown * (this.phase() == 2 ? 0.55f : this.phase() == 1 ? 0.75f : 1.0f));
		this.getNavigation().stop();
		LivingEntity target = this.getTarget();
		this.aimAt(target != null ? this.yawTo(target.position()) : this.yBodyRot);

		Action action = switch (a) {
			case SWEEP -> this.phase() >= 1 ? Action.SWEEP_TWICE : Action.SWEEP;
			case STOMP -> Action.STOMP;
			case BARRAGE -> Action.VOLLEY;
			case FAN -> Action.FISTS;
			case WAVE -> Action.SLAM;
			case BEAM, SPIN -> Action.LASER;
			case BLINK -> Action.WINDUP;
			case ROAR -> Action.ROAR;
			case CHARGE -> Action.CHARGE;
			case SHATTER -> Action.COMBO;
			case PHASE -> Action.PHASE;
			case LEAP -> Action.LEAP;
			case METEOR -> Action.SKYFALL;
			case VORTEX -> Action.VORTEX;
			case PRISON -> Action.PRISON;
			case NONE -> Action.NONE;
		};
		this.play(action);
		this.attackLength = switch (a) {
			case BLINK -> Action.WINDUP.ticks + Action.SWEEP.ticks;
			case LEAP -> LEAP_LAND + 20;
			default -> action.ticks;
		};
		switch (a) {
			case CHARGE -> this.playSound(ModSounds.ROAR, 3.0f, 1.4f);
			case PHASE -> this.playSound(ModSounds.BEAM_CHARGE, 4.0f, 0.6f);
			case BEAM, SPIN -> {
				this.playSound(ModSounds.BEAM_CHARGE, 3.0f, a == Attack.SPIN ? 0.7f : 1.0f);
				this.spinStart = this.aimYaw();
				this.spinDirection = this.random.nextBoolean() ? 1 : -1;
				this.entityData.set(BEAM_PITCH, a == Attack.SPIN ? SPIN_PITCH : 10f);
			}
			case METEOR, VORTEX, PRISON -> this.playSound(SoundEvents.EVOKER_PREPARE_SUMMON, 3.0f, 0.6f);
			default -> {
			}
		}
	}

	private void endAttack() {
		this.entityData.set(BEAM, (byte) BEAM_OFF);
		this.entityData.set(AIMING, false);
		this.play(Action.NONE);
		this.attack = Attack.NONE;
		this.leapTo = null;
		this.cage = null;
		this.chargeDir = null;
		this.globalCooldown = this.phase() == 2 ? 8 : this.phase() == 1 ? 12 : 18;
	}

	private void runAttack(ServerLevel level, LivingEntity target) {
		int t = this.attackTick++;
		switch (this.attack) {
			case SWEEP -> this.tickSweep(level, target, t);
			case STOMP -> this.tickStomp(level, target, t);
			case BARRAGE -> this.tickBarrage(level, target, t);
			case FAN -> this.tickFan(level, target, t);
			case WAVE -> this.tickWave(level, target, t);
			case BEAM -> this.tickBeam(level, target, t);
			case SPIN -> this.tickSpin(level, t);
			case BLINK -> this.tickBlink(level, target, t);
			case CHARGE -> this.tickCharge(level, target, t);
			case SHATTER -> this.tickShatter(level, target, t);
			case PHASE -> this.tickPhaseChange(level, t);
			case ROAR -> this.tickRoar(level, t);
			case LEAP -> this.tickLeap(level, target, t);
			case METEOR -> this.tickMeteorCall(level, target, t);
			case VORTEX -> this.tickVortex(level, t);
			case PRISON -> this.tickPrison(level, target, t);
			default -> {
			}
		}
		if (this.attack != Attack.NONE && this.attackTick >= this.attackLength) this.endAttack();
	}

	// ------------------------------------------------------------ close combat
	private void arcStrike(ServerLevel level, float damage, double knock) {
		Vec3 fwd = forward(this.aimYaw());
		for (LivingEntity p : this.victims(level, this.getBoundingBox().inflate(4.5, 1, 4.5))) {
			Vec3 to = p.position().subtract(this.position()).multiply(1, 0, 1);
			if (to.length() < 6 && to.normalize().dot(fwd) > 0.15) {
				this.strike(level, p, damage);
				p.knockback(knock, -fwd.x, -fwd.z);
				p.hurtMarked = true;
			}
		}
		double facing = Math.atan2(fwd.z, fwd.x);
		for (int i = -6; i <= 6; i++) {
			double a = facing + i * 0.15;
			Abilities.fx(level, ParticleTypes.SWEEP_ATTACK, this.getX() + Math.cos(a) * 3.5, this.getY() + 1.6, this.getZ() + Math.sin(a) * 3.5, 1, 0, 0, 0, 0);
			Abilities.fx(level, Abilities.dust(PALE, 1.8f), this.getX() + Math.cos(a) * 4.2, this.getY() + 1.4, this.getZ() + Math.sin(a) * 4.2, 3, 0.2, 0.3, 0.2, 0);
		}
		this.playSound(SoundEvents.PLAYER_ATTACK_SWEEP, 2.0f, 0.5f);
	}

	/** Steps into a swing so that backing off one pace is not enough. */
	private void lunge(LivingEntity target) {
		if (target == null || this.distanceTo(target) < 3.0) return;
		Vec3 fwd = forward(this.aimYaw());
		this.setDeltaMovement(fwd.x * 0.42, this.getDeltaMovement().y, fwd.z * 0.42);
	}

	private void tickSweep(ServerLevel level, LivingEntity target, int t) {
		int first = BLEND + 13, second = Action.SWEEP.ticks + BLEND + 13;
		boolean twice = this.attackLength > Action.SWEEP.ticks;
		if (t < first - 5 || (twice && t > first + 6 && t < second - 5)) this.turnTowards(target, 12f);
		if ((t >= first - 5 && t < first) || (twice && t >= second - 5 && t < second)) this.lunge(target);
		if (t == first || (twice && t == second)) this.arcStrike(level, this.dmg(10f), 1.4);
	}

	private void tickStomp(ServerLevel level, LivingEntity target, int t) {
		int impact = BLEND + 17;
		if (t < impact - 6) this.turnTowards(target, 10f);
		if (t > 4 && t < impact && t % 4 == 0) this.ring(level, this.position(), 4.5, DANGER, 1.4f);
		if (t != impact) return;
		this.shockwave(level, 4.5, this.dmg(8f), 1.6);
		for (int i = 0; i <= this.phase(); i++) this.waves.add(new Wave(this.position(), i * 11));
		this.crystalRing(level, this.position(), 4, 10, 2, 0, 50);
		this.closeTicks = 0;
	}

	private void tickShatter(ServerLevel level, LivingEntity target, int t) {
		int first = BLEND + 13, second = BLEND + 34, slam = BLEND + 67;
		if (t < first - 4 || (t > first + 5 && t < second - 4) || (t > second + 5 && t < slam - 14)) this.turnTowards(target, 12f);
		if ((t >= first - 5 && t < first) || (t >= second - 5 && t < second)) this.lunge(target);
		if (t == first || t == second) this.arcStrike(level, this.dmg(9f), 0.8);
		if (t > second && t < slam && t % 4 == 0) this.ring(level, this.position(), 9, DANGER, 1.5f);
		if (t == slam) {
			this.shockwave(level, 9, this.dmg(12f), 2.6);
			this.crystalRing(level, this.position(), 5, 14, 4, this.dmg(7f), 50);
			this.crystalRing(level, this.position(), 8.5, 20, 12, this.dmg(7f), 50);
			this.crystalRing(level, this.position(), 12, 28, 20, this.dmg(7f), 50);
		}
	}

	private void shockwave(ServerLevel level, double radius, float damage, double knock) {
		for (int r = 1; r <= (int) radius; r++) this.ring(level, this.position(), r, PALE, 1.6f);
		Abilities.fx(level, ParticleTypes.EXPLOSION, this.getX(), this.getY() + 0.5, this.getZ(), 3, 1.5, 0.2, 1.5, 0);
		for (LivingEntity p : this.victims(level, this.getBoundingBox().inflate(radius, 2, radius))) {
			if (p.distanceTo(this) > radius + 1) continue;
			this.strike(level, p, damage);
			Vec3 away = flatDirection(this.position(), p.position());
			shove(p, away.x * knock, 0.55, away.z * knock);
		}
		this.playSound(ModSounds.SLAM, 2.5f, 0.7f);
	}

	private void tickWaves(ServerLevel level) {
		Iterator<Wave> it = this.waves.iterator();
		while (it.hasNext()) {
			Wave w = it.next();
			if (w.delay > 0) {
				w.delay--;
				continue;
			}
			w.radius += 0.55;
			if (w.radius > 13) {
				it.remove();
				continue;
			}
			this.ring(level, w.center, w.radius, PALE, 1.7f);
			AABB box = new AABB(w.center, w.center).inflate(w.radius + 1, 2, w.radius + 1);
			for (LivingEntity e : this.victims(level, box)) {
				double dx = e.getX() - w.center.x, dz = e.getZ() - w.center.z, height = e.getY() - w.center.y;
				if (Math.abs(Math.sqrt(dx * dx + dz * dz) - w.radius) > 0.55 + e.getBbWidth() / 2) continue;
				if (height > 0.45 || height < -1.5 || !w.hit.add(e.getUUID())) continue;   // jumped over it
				this.strike(level, e, this.dmg(6f));
				Vec3 away = flatDirection(w.center, e.position());
				shove(e, away.x * 0.6, 0.5, away.z * 0.6);
			}
		}
	}

	// ------------------------------------------------------------ shards
	private void tickBarrage(ServerLevel level, LivingEntity target, int t) {
		this.turnTowards(target, 10f);
		if (target == null) return;
		int volley = (t - (BLEND + 23)) / 8;
		if (t >= BLEND + 23 && (t - (BLEND + 23)) % 8 == 0 && volley < 4) {   // shard_fire_1..4
			double[] heights = {3.7, 3.1, 2.6, 2.1};
			float side = this.aimYaw() + volley * 90;
			Vec3 from = this.position().add(forward(side).scale(2.4)).add(0, heights[volley], 0);
			Vec3 dir = target.getEyePosition().subtract(from).normalize();
			int spread = this.phase() >= 1 ? 4 : 2;
			CrystalShard.fire(level, this, from, dir, 0.75, this.dmg(5f), target);
			for (int i = 0; i < spread; i++) {
				float off = (i - (spread - 1) / 2f) * 0.2f;
				CrystalShard.fire(level, this, from, dir.yRot(off), 0.9, this.dmg(4f), null);
			}
			this.playSound(ModSounds.SHOOT, 2.0f, 1.2f + volley * 0.15f);
		}
		if (this.phase() == 2 && t == BLEND + 56) {                          // parting ring
			for (int i = 0; i < 14; i++) {
				float a = i * 360f / 14;
				CrystalShard.fire(level, this, this.position().add(forward(a).scale(2)).add(0, 1.0, 0), forward(a), 0.55, this.dmg(4f), null);
			}
			this.playSound(ModSounds.SHOOT, 3.0f, 0.6f);
		}
	}

	private void tickFan(ServerLevel level, LivingEntity target, int t) {
		this.turnTowards(target, 10f);
		int shot = (t - (BLEND + 17)) / 5;
		if (target == null || t < BLEND + 17 || (t - (BLEND + 17)) % 5 != 0 || shot >= 6) return;
		float yaw = this.aimYaw();
		double side = shot % 2 == 0 ? 1.55 : -1.55;                           // shoot_l, shoot_r, ...
		Vec3 from = this.position().add(forward(yaw).scale(2.0)).add(leftOf(yaw).scale(side)).add(0, 3.9, 0);
		Vec3 dir = target.getEyePosition().subtract(0, 0.4, 0).subtract(from).normalize();
		int n = this.phase() >= 1 ? 5 : 3;
		float shift = shot % 2 == 0 ? 0 : 0.11f;                              // gaps move between volleys
		for (int i = 0; i < n; i++) {
			CrystalShard.fire(level, this, from, dir.yRot((i - (n - 1) / 2f) * 0.22f + shift), 0.75, this.dmg(4f), null);
		}
		this.playSound(ModSounds.SHOOT, 2.5f, side > 0 ? 0.9f : 1.1f);
	}

	private void tickWave(ServerLevel level, LivingEntity target, int t) {
		int impact = BLEND + 24;
		if (t < impact - 6) this.turnTowards(target, 14f);
		int lines = this.phase() == 2 ? 5 : this.phase() == 1 ? 3 : 1;
		double base = Math.toRadians(this.aimYaw() + 90);
		if (t < impact && t % 4 == 0) {
			for (int l = 0; l < lines; l++) {
				double a = base + (l - (lines - 1) / 2.0) * 0.42;
				for (int i = 2; i <= 14; i += 2) {
					Abilities.fx(level, Abilities.dust(DANGER, 1.2f), this.getX() + Math.cos(a) * i, this.getY() + 0.15, this.getZ() + Math.sin(a) * i, 1, 0, 0, 0, 0);
				}
			}
		}
		if (t != impact) return;
		this.shockwave(level, 3.5, this.dmg(6f), 1.2);
		for (int l = 0; l < lines; l++) {
			double a = base + (l - (lines - 1) / 2.0) * 0.42;
			for (int i = 2; i <= 16; i++) {
				this.crystal(level, this.getX() + Math.cos(a) * i, this.getY(), this.getZ() + Math.sin(a) * i, (i - 2) * 2, this.dmg(7f), 36);
			}
		}
		if (this.phase() == 2 && target != null) this.crystalRing(level, target.position(), 3, 12, 22, this.dmg(7f), 36);
	}

	// ------------------------------------------------------------ prism beam
	/** How far a beam gets before a solid block; it shines through crystals. */
	private double beamReach(ServerLevel level, Vec3 from, Vec3 dir) {
		Vec3 end = from.add(dir.scale(BEAM_RANGE));
		Vec3 start = from;
		for (int i = 0; i < 8; i++) {
			BlockHitResult hit = level.clip(new ClipContext(start, end, ClipContext.Block.COLLIDER, ClipContext.Fluid.NONE, this));
			if (hit.getType() == HitResult.Type.MISS) return BEAM_RANGE;
			BlockState state = level.getBlockState(hit.getBlockPos());
			boolean crystal = state.is(Blocks.AMETHYST_CLUSTER) || state.is(Blocks.LARGE_AMETHYST_BUD)
					|| state.is(Blocks.MEDIUM_AMETHYST_BUD) || state.is(Blocks.SMALL_AMETHYST_BUD);
			if (!crystal) return from.distanceTo(hit.getLocation());
			start = hit.getLocation().add(dir);
			if (start.distanceTo(from) >= BEAM_RANGE) return BEAM_RANGE;
		}
		return from.distanceTo(start);
	}

	private void trackBeam(LivingEntity target, float follow, float maxStep) {
		Vec3 aim = target.position().add(0, target.getBbHeight() * 0.45, 0);
		float yaw = this.aimYaw();
		yaw += Mth.clamp(Mth.wrapDegrees(this.yawTo(aim) - yaw) * follow, -maxStep, maxStep);   // lags: run sideways to dodge
		this.aimAt(yaw);
		Vec3 to = aim.subtract(this.position().add(coreOffset(yaw)));
		double flat = Math.sqrt(to.x * to.x + to.z * to.z);
		float want = Mth.clamp((float) (-Mth.atan2(to.y, Math.max(0.5, flat)) * Mth.RAD_TO_DEG), -45f, 70f);
		float pitch = this.entityData.get(BEAM_PITCH);
		this.entityData.set(BEAM_PITCH, pitch + Mth.clamp((want - pitch) * Math.max(follow, 0.2f), -maxStep, maxStep));
	}

	private void tickBeam(ServerLevel level, LivingEntity target, int t) {
		if (t >= BEAM_FIRE_END) {                 // recovery: the chest closes
			this.entityData.set(BEAM, (byte) BEAM_OFF);
			return;
		}
		boolean firing = t >= BEAM_CHARGE_END;
		if (target != null) {
			if (firing) this.trackBeam(target, this.phase() == 2 ? 0.11f : this.phase() == 1 ? 0.09f : 0.07f, 5f);
			else this.trackBeam(target, 0.3f, 14f);
		}
		Vec3 core = this.position().add(coreOffset(this.aimYaw()));
		Vec3 dir = Vec3.directionFromRotation(this.entityData.get(BEAM_PITCH), this.aimYaw());
		double len = this.beamReach(level, core, dir);
		this.entityData.set(BEAM_LENGTH, (float) len);
		this.entityData.set(BEAM, (byte) (t < BLEND + 8 ? BEAM_OFF : firing ? BEAM_FIRE : BEAM_AIM));
		if (!firing) {
			if (t % 4 == 0) Abilities.fx(level, ParticleTypes.WITCH, core.x, core.y, core.z, 6, 0.3, 0.3, 0.3, 0.02);
			if (t == BEAM_CHARGE_END - 8) this.playSound(SoundEvents.BEACON_ACTIVATE, 3.0f, 1.8f);
			return;
		}
		int ft = t - BEAM_CHARGE_END;
		if (ft % 20 == 0) this.playSound(ModSounds.BEAM_LOOP, 3.0f, 1.0f);
		Vec3 end = core.add(dir.scale(len));
		if (ft % 3 == 0) {
			for (double d = 1; d < len; d += 2.5) {
				Vec3 p = core.add(dir.scale(d));
				Abilities.fx(level, this.random.nextBoolean() ? ParticleTypes.PORTAL : ParticleTypes.END_ROD, p.x, p.y, p.z, 1, 0.15, 0.15, 0.15, 0.02);
			}
			Abilities.fx(level, ParticleTypes.END_ROD, end.x, end.y, end.z, 6, 0.3, 0.3, 0.3, 0.08);
		}
		if (ft % 5 == 0) {
			for (LivingEntity p : this.victims(level, new AABB(core, end).inflate(1.0))) {
				AABB body = p.getBoundingBox().inflate(0.35);
				if (body.contains(core) || body.clip(core, end).isPresent()) this.burn(level, p, this.dmg(3.5f));
			}
		}
		if (ft % 4 == 0 && len < BEAM_RANGE - 0.5) {   // the scorched trail bursts into spikes once enraged
			this.crystal(level, end.x, end.y + 0.1, end.z, this.phase() >= 1 ? 14 : 2, this.phase() >= 1 ? this.dmg(6f) : 0, 30);
		}
	}

	private void burn(ServerLevel level, LivingEntity p, float damage) {
		p.hurtServer(level, this.damageSources().indirectMagic(this, this), damage);
		p.addEffect(new MobEffectInstance(MobEffects.SLOWNESS, 30, 1));
	}

	/** A full turn with the beam. Jump as it reaches you, stand close under the chest, or hide behind a pillar. */
	private void tickSpin(ServerLevel level, int t) {
		if (t >= BEAM_FIRE_END) {
			this.entityData.set(BEAM, (byte) BEAM_OFF);
			return;
		}
		boolean firing = t >= BEAM_CHARGE_END;
		boolean twin = this.phase() == 2;
		float step = firing ? 360f / (BEAM_FIRE_END - BEAM_CHARGE_END) * this.spinDirection : 0;
		float previous = this.aimYaw();
		float yaw = firing ? Mth.wrapDegrees(previous + step) : this.spinStart;
		this.aimAt(yaw);
		this.entityData.set(BEAM_PITCH, SPIN_PITCH);
		Vec3 core = this.position().add(coreOffset(yaw));
		float[] offsets = twin ? new float[] {-TWIN_SPREAD, TWIN_SPREAD} : new float[] {0};
		double[] lengths = new double[offsets.length];
		for (int i = 0; i < offsets.length; i++) {
			lengths[i] = this.beamReach(level, core, Vec3.directionFromRotation(SPIN_PITCH, yaw + offsets[i]));
		}
		this.entityData.set(BEAM_LENGTH, (float) lengths[0]);
		this.entityData.set(BEAM_LENGTH_2, (float) lengths[lengths.length - 1]);
		this.entityData.set(BEAM, (byte) (t < BLEND + 8 ? BEAM_OFF : !firing ? (twin ? BEAM_TWIN_AIM : BEAM_AIM) : twin ? BEAM_TWIN : BEAM_FIRE));
		if (!firing) {
			if (t % 3 == 0) {                              // shows which way it will turn
				for (int i = 1; i <= 8; i++) {
					Vec3 p = this.position().add(forward(yaw + this.spinDirection * i * 9).scale(6));
					Abilities.fx(level, Abilities.dust(DANGER, 2.0f - i * 0.18f), p.x, p.y + 0.3, p.z, 1, 0, 0, 0, 0);
				}
			}
			return;
		}
		if ((t - BEAM_CHARGE_END) % 20 == 0) this.playSound(ModSounds.BEAM_LOOP, 3.0f, 0.8f);
		for (int i = 0; i < offsets.length; i++) {
			Vec3 dir = Vec3.directionFromRotation(SPIN_PITCH, yaw + offsets[i]);
			Vec3 end = core.add(dir.scale(lengths[i]));
			Abilities.fx(level, ParticleTypes.END_ROD, end.x, end.y, end.z, 4, 0.2, 0.2, 0.2, 0.06);
			double flatLength = Math.sqrt((end.x - core.x) * (end.x - core.x) + (end.z - core.z) * (end.z - core.z));
			float from = previous + offsets[i];
			for (LivingEntity p : this.victims(level, this.getBoundingBox().inflate(BEAM_RANGE, 6, BEAM_RANGE))) {
				double dx = p.getX() - core.x, dz = p.getZ() - core.z, flat = Math.sqrt(dx * dx + dz * dz);
				if (flat > flatLength + 0.5 || flat < 0.3) continue;
				double half = Math.atan2(p.getBbWidth() / 2, flat) * Mth.RAD_TO_DEG;
				double swept = Mth.wrapDegrees((float) (Mth.atan2(dz, dx) * Mth.RAD_TO_DEG) - 90f - from) * this.spinDirection;
				if (swept < -half || swept >= Math.abs(step) + half) continue;
				double height = core.y - flat * Math.tan(SPIN_PITCH * Mth.DEG_TO_RAD);
				if (p.getY() > height + 0.15 || p.getY() + p.getBbHeight() < height - 0.15) continue;
				this.burn(level, p, this.dmg(7f));
				shove(p, 0, 0.25, 0);
			}
		}
	}

	// ------------------------------------------------------------ movement attacks
	private boolean inArena(Vec3 p) {
		if (this.center == null) return true;
		Vec3 c = this.center.getCenter();
		boolean bossInside = (this.getX() - c.x) * (this.getX() - c.x) + (this.getZ() - c.z) * (this.getZ() - c.z) < 22 * 22;
		return !bossInside || (p.x - c.x) * (p.x - c.x) + (p.z - c.z) * (p.z - c.z) < 21 * 21;
	}

	/** A free spot on the floor near {@code x, z}, or null. */
	private Vec3 standingSpot(ServerLevel level, double x, double y, double z) {
		BlockPos p = BlockPos.containing(x, y + 2, z);
		for (int i = 0; i < 6; i++, p = p.below()) {
			if (!level.getBlockState(p.below()).isFaceSturdy(level, p.below(), Direction.UP)) continue;
			Vec3 spot = new Vec3(x, p.getY(), z);
			AABB box = this.getType().getDimensions().makeBoundingBox(spot.x, spot.y, spot.z);
			if (this.inArena(spot) && level.noCollision(this, box)) return spot;
		}
		return null;
	}

	/** Appears behind the target and swings at once. */
	private void tickBlink(ServerLevel level, LivingEntity target, int t) {
		int jump = Action.WINDUP.ticks - 2, hit = Action.WINDUP.ticks + BLEND + 13;
		if (t == 1) this.playSound(ModSounds.DASH, 2.5f, 0.8f);
		if (t < jump) this.turnTowards(target, 20f);
		if (t < jump && t % 3 == 0) Abilities.fx(level, ParticleTypes.REVERSE_PORTAL, this.getX(), this.getY() + 2, this.getZ(), 14, 0.9, 1.4, 0.9, 0.02);
		if (t == jump && target != null) {
			Vec3 from = this.position();
			float facing = target.getYRot();
			for (float off : new float[] {180, 135, -135, 90, -90, 0}) {
				Vec3 p = target.position().add(forward(facing + off).scale(3.6));
				Vec3 spot = this.standingSpot(level, p.x, target.getY(), p.z);
				if (spot == null) continue;
				this.teleportTo(spot.x, spot.y, spot.z);
				double total = from.distanceTo(spot);
				for (double d = 0; d < total; d += 0.5) {
					Vec3 q = from.lerp(spot, d / total).add(0, 2.2, 0);
					Abilities.fx(level, Abilities.dust(PURPLE, 2.2f), q.x, q.y, q.z, 2, 0.4, 0.8, 0.4, 0);
				}
				this.playSound(ModSounds.DASH, 2.5f, 1.3f);
				break;
			}
			this.aimAt(this.yawTo(target.position()));
		}
		if (t == Action.WINDUP.ticks) this.play(Action.SWEEP);
		if (t > Action.WINDUP.ticks && t < hit - 6) this.turnTowards(target, 14f);
		if (t == hit) this.arcStrike(level, this.dmg(11f), 1.5);
	}

	private void tickCharge(ServerLevel level, LivingEntity target, int t) {
		int lock = BLEND + 12, go = Action.WINDUP.ticks, stop = go + 18;
		if (t < lock) this.turnTowards(target, 15f);
		Vec3 dir = forward(this.aimYaw());
		if (t < go && t % 2 == 0) {
			for (int i = 2; i <= 18; i++) {
				Abilities.fx(level, Abilities.dust(DANGER, 1.3f), this.getX() + dir.x * i, this.getY() + 0.15, this.getZ() + dir.z * i, 1, 0.3, 0, 0.3, 0);
			}
		}
		if (t == go) {
			this.chargeDir = dir;
			this.chargeHit.clear();
		}
		if (t < go || t >= stop || this.chargeDir == null) return;
		if (!this.inArena(this.position().add(this.chargeDir.scale(1.5)))) {   // pull up at the edge of the arena
			this.chargeDir = null;
			this.setDeltaMovement(0, this.getDeltaMovement().y, 0);
			return;
		}
		this.setDeltaMovement(this.chargeDir.x * 1.0, this.getDeltaMovement().y, this.chargeDir.z * 1.0);
		Abilities.fx(level, Abilities.dust(PURPLE, 2.0f), this.getX(), this.getY() + 0.4, this.getZ(), 6, 0.8, 0.2, 0.8, 0);
		if (t % 2 == 0) this.crystal(level, this.getX() - this.chargeDir.x * 2.5, this.getY(), this.getZ() - this.chargeDir.z * 2.5, 4, 0, 30);
		for (LivingEntity p : this.victims(level, this.getBoundingBox().inflate(0.9))) {
			if (!this.chargeHit.add(p.getUUID())) continue;
			this.strike(level, p, this.dmg(12f));
			shove(p, this.chargeDir.x * 2.4, 0.7, this.chargeDir.z * 2.4);
			this.playSound(SoundEvents.PLAYER_ATTACK_KNOCKBACK, 2.0f, 0.5f);
		}
		if (t > go + 2 && this.horizontalCollision) {      // rammed a wall or a pillar: stunned, hit it now
			this.shockwave(level, 4.5, this.dmg(6f), 1.5);
			this.stun(level, 50);
		}
	}

	private void tickLeap(ServerLevel level, LivingEntity target, int t) {
		if (t < LEAP_START - 3) this.turnTowards(target, 25f);
		if (t == LEAP_START) {
			this.leapFrom = this.position();
			this.leapTo = this.position();
			if (target != null) {
				Vec3 want = target.position();
				for (int i = 0; i < 10; i++) {
					Vec3 p = want.lerp(this.leapFrom, i / 10.0);
					this.crystals.crush(level, this.getType().getDimensions().makeBoundingBox(p.x, p.y, p.z));
					Vec3 spot = this.standingSpot(level, p.x, want.y, p.z);
					if (spot != null) {
						this.leapTo = spot;
						break;
					}
				}
				this.aimAt(this.yawTo(this.leapTo));
			}
			this.playSound(ModSounds.DASH, 3.0f, 0.6f);
		}
		if (this.leapTo == null) return;
		if (t >= LEAP_START && t < LEAP_LAND) {
			double f = (t - LEAP_START + 1) / (double) (LEAP_LAND - LEAP_START);
			Vec3 next = this.leapFrom.lerp(this.leapTo, f).add(0, 20 * f * (1 - f), 0);
			this.setDeltaMovement(next.subtract(this.position()));
			this.resetFallDistance();
			if (t % 3 == 0) this.ring(level, this.leapTo, 5, DANGER, 1.8f);
		}
		if (t == LEAP_LAND) {
			this.setDeltaMovement(Vec3.ZERO);
			this.shockwave(level, 5, this.dmg(11f), 1.8);
			this.waves.add(new Wave(this.position(), 5));
			if (this.phase() >= 1) this.waves.add(new Wave(this.position(), 17));
			this.crystalRing(level, this.position(), 5.5, 16, 2, 0, 40);
			Abilities.fx(level, ParticleTypes.EXPLOSION_EMITTER, this.getX(), this.getY() + 0.5, this.getZ(), 1, 0, 0, 0, 0);
		}
	}

	@Override
	public boolean causeFallDamage(double fallDistance, float damageModifier, DamageSource source) {
		return false;
	}

	// ------------------------------------------------------------ crystal meteors
	private void tickMeteorCall(ServerLevel level, LivingEntity target, int t) {
		this.turnTowards(target, 8f);
		int first = BLEND + 14;
		if (t < first || (t - first) % 14 != 0 || t > first + 28) return;
		List<LivingEntity> near = this.victims(level, this.getBoundingBox().inflate(28, 8, 28));
		for (int i = 0; i < Math.min(4, near.size()); i++) {
			LivingEntity v = near.get(i);
			this.callMeteor(level, v.position());
			int extra = this.phase() == 2 ? 5 : this.phase() == 1 ? 3 : 2;
			for (int k = 0; k < extra; k++) {
				double a = this.random.nextDouble() * Math.PI * 2, r = 3 + this.random.nextDouble() * 5;
				this.callMeteor(level, v.position().add(Math.cos(a) * r, 0, Math.sin(a) * r));
			}
		}
		this.playSound(SoundEvents.BEACON_POWER_SELECT, 3.0f, 1.6f);
	}

	private void callMeteor(ServerLevel level, Vec3 near) {
		BlockPos p = BlockPos.containing(near.x, near.y + 0.5, near.z);
		for (int i = 0; i < 6 && !level.getBlockState(p.below()).isFaceSturdy(level, p.below(), Direction.UP); i++) p = p.below();
		Vec3 at = new Vec3(near.x, p.getY(), near.z);
		this.meteors.add(new Meteor(at));
		for (int i = 0; i < 3; i++) {
			Vec3 from = at.add((i - 1) * 0.3, 13 + i * 0.4, (i % 2) * 0.3);
			CrystalShard.fire(level, this, from, new Vec3(0, -1, 0), 13.0 / METEOR_FALL / 0.95, 0, null).harmless();
		}
	}

	private void tickMeteors(ServerLevel level) {
		Iterator<Meteor> it = this.meteors.iterator();
		while (it.hasNext()) {
			Meteor m = it.next();
			if (m.ticks % 3 == 0) {
				this.ring(level, m.at, 2.2, DANGER, 1.3f);
				this.ring(level, m.at, 2.2 * m.ticks / METEOR_FALL, DANGER, 1.0f);
			}
			if (--m.ticks > 0) continue;
			it.remove();
			Abilities.fx(level, ParticleTypes.EXPLOSION, m.at.x, m.at.y + 0.5, m.at.z, 2, 0.6, 0.2, 0.6, 0);
			Abilities.fx(level, Abilities.dust(PALE, 2.0f), m.at.x, m.at.y + 0.6, m.at.z, 24, 0.9, 0.5, 0.9, 0);
			level.playSound(null, m.at.x, m.at.y, m.at.z, SoundEvents.AMETHYST_BLOCK_BREAK, net.minecraft.sounds.SoundSource.HOSTILE, 2.5f, 0.6f);
			for (LivingEntity v : this.victims(level, new AABB(m.at, m.at).inflate(2.2, 2.5, 2.2))) {
				this.strike(level, v, this.dmg(9f));
				shove(v, 0, 0.6, 0);
			}
			for (Direction d : Direction.Plane.HORIZONTAL) {
				this.crystal(level, m.at.x + d.getStepX(), m.at.y, m.at.z + d.getStepZ(), 0, 0, 30);
			}
		}
	}

	// ------------------------------------------------------------ resonance vortex
	/** Drags everyone in with pulses of resonance, then bursts. Run out between the pulls. */
	private void tickVortex(ServerLevel level, int t) {
		int nova = BLEND + 62;
		Vec3 core = this.position().add(coreOffset(this.aimYaw()));
		if (t < nova && t % 4 == 0) {
			this.ring(level, this.position(), 7, DANGER, 1.6f);
			for (int i = 0; i < 16; i++) {
				double a = this.random.nextDouble() * Math.PI * 2, r = 4 + this.random.nextDouble() * 8;
				Vec3 from = this.position().add(Math.cos(a) * r, 0.3 + this.random.nextDouble() * 2, Math.sin(a) * r);
				Vec3 to = core.subtract(from).scale(0.12);
				Abilities.fx(level, ParticleTypes.END_ROD, from.x, from.y, from.z, 0, to.x, to.y, to.z, 1.0);
			}
		}
		if (t >= BLEND + 16 && t <= BLEND + 46 && (t - (BLEND + 16)) % 10 == 0) {
			for (LivingEntity v : this.victims(level, this.getBoundingBox().inflate(18, 6, 18))) {
				if (this.distanceTo(v) < 3.5) continue;
				Vec3 in = flatDirection(v.position(), this.position());
				v.setDeltaMovement(in.x * 0.75, 0.3, in.z * 0.75);
				v.hurtMarked = true;
				Abilities.line(level, v.position().add(0, 1, 0), core, Abilities.dust(PURPLE, 1.2f));
			}
			this.playSound(SoundEvents.WARDEN_HEARTBEAT, 4.0f, 1.4f);
			this.playSound(ModSounds.BEAM_CHARGE, 2.0f, 1.6f);
		}
		if (t == nova) {
			this.shockwave(level, 7, this.dmg(13f), 2.4);
			Abilities.fx(level, ParticleTypes.EXPLOSION_EMITTER, this.getX(), this.getY() + 2, this.getZ(), 2, 1, 0.5, 1, 0);
			Abilities.fx(level, ParticleTypes.END_ROD, core.x, core.y, core.z, 120, 0.5, 0.5, 0.5, 0.6);
			if (this.phase() >= 1) this.waves.add(new Wave(this.position(), 8));
		}
	}

	// ------------------------------------------------------------ crystal cage
	/** Walls in the target with one gap, then spikes fill the cage. */
	private void tickPrison(ServerLevel level, LivingEntity target, int t) {
		this.turnTowards(target, 10f);
		int rise = BLEND + 10, spikes = BLEND + 42;
		if (t == rise && target != null) {
			this.cage = target.blockPosition();
			List<Direction> sides = new ArrayList<>();
			Direction.Plane.HORIZONTAL.forEach(sides::add);
			Vec3 toBoss = flatDirection(target.position(), this.position());
			sides.removeIf(d -> d.getStepX() * toBoss.x + d.getStepZ() * toBoss.z > 0.7);
			Direction gap = sides.get(this.random.nextInt(sides.size()));
			for (int dx = -2; dx <= 2; dx++) {
				for (int dz = -2; dz <= 2; dz++) {
					if (Math.max(Math.abs(dx), Math.abs(dz)) != 2 || (Math.abs(dx) == 2 && Math.abs(dz) == 2)) continue;
					if (dx == gap.getStepX() * 2 && dz == gap.getStepZ() * 2) continue;
					for (int dy = 0; dy < 2; dy++) {
						BlockPos p = this.cage.offset(dx, dy, dz);
						if (level.getEntitiesOfClass(LivingEntity.class, new AABB(p)).isEmpty()) this.crystals.raise(level, p, spikes - rise + 25);
					}
				}
			}
			BlockPos out = this.cage.relative(gap, 2);
			Abilities.fx(level, ParticleTypes.END_ROD, out.getX() + 0.5, out.getY() + 1, out.getZ() + 0.5, 30, 0.2, 0.8, 0.2, 0.02);
			this.playSound(ModSounds.CRYSTAL_GROW, 3.0f, 0.5f);
		}
		if (this.cage == null) return;
		Vec3 mid = Vec3.atBottomCenterOf(this.cage);
		if (t > rise && t < spikes && t % 4 == 0) {
			for (int dx = -1; dx <= 1; dx++) {
				for (int dz = -1; dz <= 1; dz++) {
					Abilities.fx(level, Abilities.dust(DANGER, 1.4f), mid.x + dx, mid.y + 0.15, mid.z + dz, 2, 0.3, 0, 0.3, 0);
				}
			}
		}
		if (t == spikes) {
			for (LivingEntity v : this.victims(level, new AABB(mid, mid).inflate(1.6, 2.5, 1.6))) {
				this.strike(level, v, this.dmg(11f));
				shove(v, 0, 0.9, 0);
			}
			for (int dx = -1; dx <= 1; dx++) {
				for (int dz = -1; dz <= 1; dz++) this.crystal(level, mid.x + dx, mid.y, mid.z + dz, 0, 0, 24);
			}
			level.playSound(null, mid.x, mid.y, mid.z, SoundEvents.AMETHYST_BLOCK_BREAK, net.minecraft.sounds.SoundSource.HOSTILE, 3.0f, 0.5f);
		}
	}

	// ------------------------------------------------------------ phase changes
	private void tickRoar(ServerLevel level, int t) {
		if (t == BLEND + 12) {
			this.playSound(ModSounds.ROAR, 5.0f, 1.0f);
			this.shockwave(level, 9, 6f, 2.8);
		}
		if (t == BLEND + 24) this.raisePylons(level);
	}

	private void tickPhaseChange(ServerLevel level, int t) {
		if (t != Action.STAGGER.ticks + BLEND + 12) return;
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

	// ------------------------------------------------------------ phase two: resonance pillars the player must mine
	@Override
	protected void onEnrage(ServerLevel level) {
		super.onEnrage(level);
		this.entityData.set(PHASE, (byte) 1);
		this.pylonsPending = true;
		if (this.attack != Attack.NONE) this.endAttack();
		this.startAttack(level, Attack.ROAR);
		Abilities.announce(level, this, Component.translatable("boss.overworld_reborn.pylons").withStyle(ChatFormatting.LIGHT_PURPLE));
	}

	private void raisePylons(ServerLevel level) {
		this.pylonsPending = false;
		BlockPos c = this.center != null ? this.center : this.blockPosition();
		this.crystals.crumbleAll(level);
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
		LivingEntity target = this.getTarget();
		if (this.tickCount % 35 == 0 && target != null && target.isAlive()) {   // the pillars shoot in turn
			BlockPos p = this.pylons.get((this.tickCount / 35) % this.pylons.size());
			Vec3 from = p.getCenter().add(0, 3.0, 0);
			CrystalShard.fire(level, this, from, target.getEyePosition().subtract(from), 0.6, this.dmg(3f), target);
		}
	}

	private void removePylons(ServerLevel level) {
		for (BlockPos base : this.pylons) {
			for (int dy = 2; dy >= 0; dy--) {
				BlockPos p = base.above(dy);
				BlockState state = level.getBlockState(p);
				if (state.is(Blocks.AMETHYST_BLOCK) || state.is(Blocks.BUDDING_AMETHYST) || state.is(Blocks.AMETHYST_CLUSTER)) {
					level.removeBlock(p, false);
					level.levelEvent(2001, p, Block.getId(state));
				}
			}
		}
		this.pylons.clear();
	}

	private BlockPos findArenaCenter(ServerLevel level) {
		BlockPos home = this.blockPosition();
		for (BlockPos p : BlockPos.betweenClosed(home.offset(-6, -3, -6), home.offset(6, 3, 6))) {
			if (level.getBlockState(p).is(Blocks.LODESTONE) || level.getBlockState(p).is(Blocks.TRIAL_SPAWNER)) return p.immutable();
		}
		return home;
	}

	// ------------------------------------------------------------ saving
	@Override
	protected void addAdditionalSaveData(ValueOutput output) {
		super.addAdditionalSaveData(output);
		output.putInt("ColossusPhase", this.phase());
		output.putBoolean("PylonsPending", this.pylonsPending);
		if (this.center != null) output.store("ArenaCenter", BlockPos.CODEC, this.center);
		output.store("Pylons", BlockPos.CODEC.listOf(), this.pylons);
		output.store("Crystals", BlockPos.CODEC.listOf(), this.crystals.positions());
	}

	@Override
	protected void readAdditionalSaveData(ValueInput input) {
		super.readAdditionalSaveData(input);
		int phase = input.getIntOr("ColossusPhase", 0);
		this.entityData.set(PHASE, (byte) phase);
		if (phase > 0) this.restoreEnraged(phase == 2 ? BossEvent.BossBarColor.WHITE : BossEvent.BossBarColor.RED);
		this.pylonsPending = input.getBooleanOr("PylonsPending", false);
		this.center = input.read("ArenaCenter", BlockPos.CODEC).orElse(null);
		this.pylons.clear();
		input.read("Pylons", BlockPos.CODEC.listOf()).ifPresent(this.pylons::addAll);
		input.read("Crystals", BlockPos.CODEC.listOf()).ifPresent(this.crystals::restore);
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
			if (this.attack == Attack.NONE && !this.isStaggered()) this.triggerAnim("flinch", "hurt");
			this.playSound(ModSounds.HURT, 1.6f, 0.9f + this.random.nextFloat() * 0.2f);
		}
		return hurt;
	}

	@Override
	protected void onStagger(ServerLevel level) {
		if (!this.interruptible()) return;
		if (this.attack != Attack.NONE) this.endAttack();
		this.play(Action.STAGGER);
		this.staggerAnimTicks = Action.STAGGER.ticks;
	}

	@Override
	protected SoundEvent getDeathSound() {
		return ModSounds.DEATH;
	}

	/** Takes everything the fight put into the world with it. */
	private void cleanUp(ServerLevel level) {
		this.crystals.crumbleAll(level);
		this.removePylons(level);
		this.waves.clear();
		this.meteors.clear();
	}

	@Override
	public void die(DamageSource source) {
		super.die(source);
		if (this.level() instanceof ServerLevel level && this.isDeadOrDying()) {
			if (this.attack != Attack.NONE) this.endAttack();
			this.cleanUp(level);
		}
	}

	@Override
	public void remove(Entity.RemovalReason reason) {
		if (this.level() instanceof ServerLevel level && reason.shouldDestroy()) this.cleanUp(level);
		super.remove(reason);
	}

	@Override
	protected void tickDeath() {
		this.deathTime++;
		if (this.level() instanceof ServerLevel level) {
			if (this.deathTime % 4 == 0) {
				Abilities.fx(level, Abilities.dust(PALE, 2.0f), this.getX(), this.getY() + 2.5, this.getZ(), 20, 1.2, 1.6, 1.2, 0.1);
				this.playSound(SoundEvents.AMETHYST_CLUSTER_BREAK, 2.0f, 0.5f + this.deathTime / 120f);
			}
			if (this.deathTime >= BLEND + 104 && !this.isRemoved()) {      // the whole death animation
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
		RawAnimation idle = RawAnimation.begin().thenLoop(BossAnims.a(MODEL, "idle"));
		RawAnimation walk = RawAnimation.begin().thenLoop(BossAnims.a(MODEL, "walk"));
		RawAnimation run = RawAnimation.begin().thenLoop(BossAnims.a(MODEL, "run"));
		RawAnimation death = RawAnimation.begin().thenPlayAndHold(BossAnims.a(MODEL, "death"));
		RawAnimation orbitIdle = RawAnimation.begin().thenLoop(BossAnims.a(MODEL, "orbit_idle"));
		RawAnimation orbitFast = RawAnimation.begin().thenLoop(BossAnims.a(MODEL, "orbit_fast"));
		controllers.add(new AnimationController<Colossus>("main", BLEND, test -> {
					test.setControllerSpeed(1.0f);
					if (this.isDeadOrDying()) return test.setAndContinue(death);
					Action action = Action.values()[this.entityData.get(ACTION)];
					if (action != Action.NONE) {
						int sequence = this.entityData.get(ACTION_SEQ);
						if (sequence != this.seenSequence) {           // the same animation twice in a row must restart
							this.seenSequence = sequence;
							if (action.animation.equals(test.controller().getCurrentRawAnimation())) test.controller().reset();
						}
						return test.setAndContinue(action.animation);
					}
					double v = this.smoothedSpeed;
					if (v > 0.22) {
						test.setControllerSpeed((float) Mth.clamp(v / 0.3, 0.8, 1.6));
						return test.setAndContinue(run);
					}
					if (v > 0.015 || this.entityData.get(WALKING)) {
						test.setControllerSpeed((float) Mth.clamp(v / 0.12, 0.7, 1.8));
						return test.setAndContinue(walk);
					}
					return test.setAndContinue(idle);
				}),
				new AnimationController<Colossus>("orbit", 10, test -> this.isDeadOrDying() ? PlayState.STOP
						: test.setAndContinue(this.entityData.get(BEAM) != BEAM_OFF ? orbitFast : orbitIdle)),
				new AnimationController<Colossus>("flinch", 0, test -> PlayState.STOP)
						.triggerableAnim("hurt", RawAnimation.begin().thenPlay(BossAnims.a(MODEL, "hurt"))));
	}

	@Override
	public AnimatableInstanceCache getAnimatableInstanceCache() {
		return this.cache;
	}
}
