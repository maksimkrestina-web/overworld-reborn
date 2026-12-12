package com.overworldreborn.entity;

import java.util.ArrayList;
import java.util.HashSet;
import java.util.List;
import java.util.Optional;
import java.util.Set;
import java.util.UUID;

import com.overworldreborn.entity.fx.Cinema;
import com.overworldreborn.entity.fx.ColossusFx;
import com.overworldreborn.entity.fx.ColossusFx.Kind;
import com.overworldreborn.entity.fx.HeaveBlock;
import com.overworldreborn.registry.ModSounds;
import net.minecraft.ChatFormatting;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.particles.BlockParticleOption;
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
 * animation and acts on specific ticks. What it does to the arena is shown with real geometry
 * ({@link ColossusFx}: crystals bursting from the floor, runes, shockwave walls, falling crystal masses, and
 * {@link HeaveBlock}: the floor itself heaving) and with camera shake, flashes and cinema bars ({@link Cinema}).
 * Particles are only accents.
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
	@SuppressWarnings("unchecked")
	private static final EntityDataAccessor<Optional<BlockPos>>[] PYLON = new EntityDataAccessor[] {
			SynchedEntityData.defineId(Colossus.class, EntityDataSerializers.OPTIONAL_BLOCK_POS),
			SynchedEntityData.defineId(Colossus.class, EntityDataSerializers.OPTIONAL_BLOCK_POS),
			SynchedEntityData.defineId(Colossus.class, EntityDataSerializers.OPTIONAL_BLOCK_POS),
			SynchedEntityData.defineId(Colossus.class, EntityDataSerializers.OPTIONAL_BLOCK_POS)};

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
	private static final int METEOR_FALL = 30, BOULDER_FLIGHT = 20;
	private static final float BOULDER_GRAVITY = 0.06f;
	/** Model size of a crystal formation per unit of "size" in the attack code. */
	private static final float SPIKE_SCALE = 1.35f;
	private static final String MODEL = "amethyst_colossus";
	private static final int RED = ColossusFx.RED, VIOLET = ColossusFx.VIOLET, PALE = ColossusFx.PALE;

	/** Body animations with their on-screen length in ticks. */
	private enum Action {
		NONE, SWEEP("attack_hook_r", 26), SWEEP_TWICE("attack_hook_r", 26, "attack_hook_l", 26), STOMP("attack_stomp", 34),
		SLAM("attack_slam", 54), VOLLEY("shard_volley", 64), FISTS("shoot_projectiles", 58), LASER("laser", 132),
		WINDUP("dash_windup", 18), CHARGE("dash_windup", 18, "dash", 10, "dash_end", 20), ROAR("roar", 68),
		STAGGER("stagger", 30), PHASE("stagger", 30, "roar", 68), COMBO("attack_combo", 97), LEAP("leap_slam", 52),
		SKYFALL("skyfall", 70), VORTEX("vortex", 80), PRISON("prison", 60), SPAWN("spawn", 112),
		BOULDER("boulder_throw", 60), FOREST("forest", 90);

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
		SHATTER(200), PHASE(0), LEAP(150), METEOR(260), VORTEX(280), PRISON(300), SPIN(360), INTRO(0), BOULDER(220), FOREST(340);

		final int cooldown;

		Attack(int cooldown) {
			this.cooldown = cooldown;
		}
	}

	/** A heave travelling outward along the floor: the blocks jump as it passes. Jump over it. */
	private static final class Wave {
		final Vec3 center;
		final Set<UUID> hit = new HashSet<>();
		final Set<Long> popped = new HashSet<>();
		final double speed, max;
		final float damage, lift;
		int delay;
		double radius = 1.2;

		Wave(Vec3 center, int delay, double speed, double max, float damage, float lift) {
			this.center = center;
			this.delay = delay;
			this.speed = speed;
			this.max = max;
			this.damage = damage;
			this.lift = lift;
		}
	}

	/** Something big on its way down: a meteor or a thrown boulder. */
	private static final class Falling {
		final Vec3 at;
		final boolean boulder;
		int ticks;

		Falling(Vec3 at, int ticks, boolean boulder) {
			this.at = at;
			this.ticks = ticks;
			this.boulder = boulder;
		}
	}

	private final AnimatableInstanceCache cache = GeckoLibUtil.createInstanceCache(this);
	private final List<BlockPos> pylons = new ArrayList<>();
	private final ColossusHazards hazards = new ColossusHazards(this.pylons);
	private final List<Wave> waves = new ArrayList<>();
	private final List<Falling> falling = new ArrayList<>();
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
	private int heaveBudget;
	private int soundBudget;
	private boolean pylonsPending;
	private boolean awakened;
	private BlockPos center;
	private Vec3 chargeDir;
	private Vec3 leapFrom;
	private Vec3 leapTo;
	private BlockPos cage;
	private ColossusFx held;
	private ColossusFx vortexFx;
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
		for (EntityDataAccessor<Optional<BlockPos>> p : PYLON) builder.define(p, Optional.empty());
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

	private static float yawBetween(Vec3 from, Vec3 to) {
		return (float) (Mth.atan2(to.z - from.z, to.x - from.x) * Mth.RAD_TO_DEG) - 90f;
	}

	private float yawTo(Vec3 p) {
		return yawBetween(this.position(), p);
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

	/** Bases of the standing resonance pillars, for the tethers drawn to the boss. */
	public List<BlockPos> pylonBases() {
		List<BlockPos> list = new ArrayList<>(4);
		for (EntityDataAccessor<Optional<BlockPos>> p : PYLON) this.entityData.get(p).ifPresent(list::add);
		return list;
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
		Vec3 d = to.subtract(from).multiply(1, 0, 1);
		return d.lengthSqr() < 1.0e-6 ? new Vec3(1, 0, 0) : d.normalize();
	}

	// ------------------------------------------------------------ staging helpers
	/** The walking surface at or near {@code p}. */
	private static Vec3 floor(ServerLevel level, Vec3 p) {
		BlockPos b = BlockPos.containing(p.x, p.y + 3, p.z);
		for (int i = 0; i < 9; i++, b = b.below()) {
			BlockPos below = b.below();
			BlockState here = level.getBlockState(b), ground = level.getBlockState(below);
			if (!ground.is(Blocks.BARRIER) && ground.isFaceSturdy(level, below, Direction.UP)
					&& (here.is(Blocks.BARRIER) || here.getCollisionShape(level, b).isEmpty())) {
				return new Vec3(p.x, b.getY(), p.z);
			}
		}
		return p;
	}

	private void heave(ServerLevel level, BlockPos floorBlock, float lift, int duration) {
		if (this.heaveBudget <= 0) return;
		if (HeaveBlock.pop(level, floorBlock, lift, duration)) this.heaveBudget--;
	}

	private void sound(ServerLevel level, Vec3 at, SoundEvent sound, float volume, float pitch) {
		if (this.soundBudget-- > 0) level.playSound(null, at.x, at.y, at.z, sound, SoundSource.HOSTILE, volume, pitch);
	}

	/** A rune on the floor that fills up in {@code ticks}: the moment it is full, something hits there. */
	private void rune(ServerLevel level, Vec3 at, double radius, int ticks, int color) {
		ColossusFx.create(level, Kind.RUNE, floor(level, at), this.random.nextFloat() * 360, (float) radius, ticks + 8).timer(ticks).color(color).spawn();
	}

	/** A glowing lane along the floor, from {@code from} in the direction {@code yaw}. */
	private void lane(ServerLevel level, Vec3 from, float yaw, double length, double width, int ticks, int color) {
		ColossusFx.create(level, Kind.LINE, floor(level, from), yaw, (float) width, ticks + 8).length((float) length).timer(ticks).color(color).spawn();
	}

	/** A crystal bursting out of the floor after {@code delay} ticks. Positive {@code tilt} leans it away from where {@code faceYaw} looks. */
	private void spike(Vec3 at, int delay, float damage, float size, float tilt, float faceYaw, int life) {
		this.hazards.spike(at, delay, damage, size, tilt, faceYaw, life);
	}

	/** Crystals on a circle, leaning outward by {@code outward} degrees. */
	private void spikeRing(Vec3 c, double radius, int count, int delay, float damage, float size, float outward, int life) {
		double spin = this.random.nextDouble() * Math.PI * 2;
		for (int i = 0; i < count; i++) {
			double a = spin + i * Math.PI * 2 / count;
			Vec3 p = c.add(Math.cos(a) * radius, 0, Math.sin(a) * radius);
			this.spike(p, delay, damage, size * (0.85f + this.random.nextFloat() * 0.3f), outward, yawBetween(p, c), life);
		}
	}

	private void erupt(ServerLevel level, ColossusHazards.Spike s) {
		Vec3 at = floor(level, s.at);
		float size = s.size * SPIKE_SCALE;
		ColossusFx.create(level, Kind.SPIKE, at, s.yaw, size, s.life).tilt(s.tilt).spawn();
		BlockPos under = BlockPos.containing(at.x, at.y - 1, at.z);
		if (s.damage > 0) {
			double r = 0.35 + 0.5 * size;
			for (LivingEntity v : this.victims(level, new AABB(at, at).inflate(r + 0.5, 0.5, r + 0.5).expandTowards(0, 2.2 * size, 0))) {
				double dx = v.getX() - at.x, dz = v.getZ() - at.z;
				if (Math.sqrt(dx * dx + dz * dz) > r + v.getBbWidth() / 2) continue;
				this.strike(level, v, s.damage);
				shove(v, 0, 0.7, 0);
			}
		}
		if (s.size >= 0.8) {
			this.heave(level, under, 0.3f, 8);
			for (Direction d : Direction.Plane.HORIZONTAL) this.heave(level, under.relative(d), 0.18f, 7);
		}
		Abilities.fx(level, new BlockParticleOption(ParticleTypes.BLOCK, level.getBlockState(under)), at.x, at.y + 0.1, at.z, (int) (4 + 6 * s.size), 0.35 * s.size, 0.1, 0.35 * s.size, 0.15);
		this.sound(level, at, SoundEvents.AMETHYST_CLUSTER_BREAK, 1.3f, 1.25f - s.size * 0.35f);
	}

	/** Crystal fragments thrown from {@code at}. */
	private void debris(ServerLevel level, Vec3 at, int count, double speed, float size) {
		for (int i = 0; i < count; i++) {
			double a = this.random.nextDouble() * Math.PI * 2, h = speed * (0.35 + this.random.nextDouble() * 0.65);
			Vec3 v = new Vec3(Math.cos(a) * h, speed * (0.6 + this.random.nextDouble() * 0.7), Math.sin(a) * h);
			ColossusFx.create(level, Kind.CHUNK, at, this.random.nextFloat() * 360, size * (0.7f + this.random.nextFloat() * 0.6f), 24 + this.random.nextInt(10))
					.motion(v, 0.05f).spawn();
		}
	}

	/** A slam: the shockwave wall, the floor heaving outward, damage and knockback, and the camera shaking. */
	private void impact(ServerLevel level, Vec3 at, double radius, float damage, double knock, float shake) {
		at = floor(level, at);
		ColossusFx.create(level, Kind.RING, at, 0, (float) (0.8 + radius * 0.08), 12).length((float) (radius + 1.5)).color(PALE).spawn();
		this.waves.add(new Wave(at, 0, 1.0, radius + 1, 0, 0.45f));
		for (LivingEntity p : this.victims(level, new AABB(at, at).inflate(radius + 1, 2.5, radius + 1))) {
			if (p.position().distanceTo(at) > radius + 1) continue;
			if (damage > 0) this.strike(level, p, damage);
			Vec3 away = flatDirection(at, p.position());
			shove(p, away.x * knock, 0.55, away.z * knock);
		}
		Cinema.shake(level, at, radius * 3 + 10, shake, 14);
		Abilities.fx(level, ParticleTypes.EXPLOSION, at.x, at.y + 0.5, at.z, 2, radius * 0.25, 0.2, radius * 0.25, 0);
		level.playSound(null, at.x, at.y, at.z, ModSounds.SLAM, SoundSource.HOSTILE, 2.5f, 0.7f);
		level.playSound(null, at.x, at.y, at.z, SoundEvents.GENERIC_EXPLODE.value(), SoundSource.HOSTILE, 1.4f, 0.55f);
	}

	/** A heave rolling out to {@code max} blocks that hurts whoever is on the floor where it passes. */
	private void groundWave(ServerLevel level, Vec3 at, int delay, double max, float damage) {
		at = floor(level, at);
		this.waves.add(new Wave(at, delay, 0.55, max, damage, 0.6f));
		ColossusFx.create(level, Kind.RING, at, 0, 0.9f, delay + (int) ((max - 0.6) / 0.55)).length((float) max).timer(1).color(VIOLET).spawn();
	}

	// ------------------------------------------------------------ main loop
	@Override
	protected void customServerAiStep(ServerLevel level) {
		super.customServerAiStep(level);
		this.heaveBudget = 26;            // floor blocks set jumping per tick: keeps phones smooth
		this.soundBudget = 4;
		if (this.center == null) this.center = this.findArenaCenter(level);
		boolean charging = this.attack == Attack.CHARGE && this.attackTick > Action.WINDUP.ticks;
		this.hazards.tick(level, this.getBoundingBox().inflate(charging ? 1.2 : 0.3, 0, charging ? 1.2 : 0.3), s -> this.erupt(level, s));
		this.tickWaves(level);
		this.tickFalling(level);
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
		if (!this.awakened && target instanceof Player && this.distanceTo(target) < 40) {
			this.awakened = true;
			this.setInvulnerableFor(Action.SPAWN.ticks);
			this.startAttack(level, Attack.INTRO);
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
		if (this.tickCount % 18 == 0 && this.getDeltaMovement().horizontalDistanceSqr() > 0.003) {
			this.playSound(ModSounds.STEP, 1.5f, 0.9f);
			Cinema.shake(level, this.position(), 9, 0.12f, 5);
		}
		if (--this.globalCooldown <= 0) this.chooseAttack(level, target, dist);
	}

	/** Roars, the awakening, the frenzy transition and a jump in mid-air cannot be cut short. */
	private boolean interruptible() {
		return this.attack != Attack.ROAR && this.attack != Attack.PHASE && this.attack != Attack.INTRO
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
			if (phase >= 1) this.offer(pool, Attack.FOREST, 2);
		} else if (dist < 15) {
			if (phase >= 1) this.offer(pool, Attack.CHARGE, phase == 2 ? 5 : 3);
			if (phase >= 1) this.offer(pool, Attack.SPIN, 4);
			if (phase >= 1) this.offer(pool, Attack.FOREST, 4);
			this.offer(pool, Attack.BARRAGE, 3);
			this.offer(pool, Attack.FAN, 3);
			this.offer(pool, Attack.WAVE, 3);
			this.offer(pool, Attack.BEAM, 3);
			this.offer(pool, Attack.BLINK, 1);
			this.offer(pool, Attack.LEAP, 4);
			this.offer(pool, Attack.METEOR, 4);
			this.offer(pool, Attack.VORTEX, 4);
			this.offer(pool, Attack.PRISON, 3);
			this.offer(pool, Attack.BOULDER, 4);
		} else {
			this.offer(pool, Attack.BLINK, 4);
			this.offer(pool, Attack.LEAP, 5);
			if (phase >= 1) this.offer(pool, Attack.CHARGE, 3);
			this.offer(pool, Attack.BEAM, 3);
			this.offer(pool, Attack.BARRAGE, 2);
			this.offer(pool, Attack.METEOR, 4);
			this.offer(pool, Attack.BOULDER, 5);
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
			case INTRO -> Action.SPAWN;
			case BOULDER -> Action.BOULDER;
			case FOREST -> Action.FOREST;
			case NONE -> Action.NONE;
		};
		this.play(action);
		this.attackLength = switch (a) {
			case BLINK -> Action.WINDUP.ticks + Action.SWEEP.ticks;
			case LEAP -> LEAP_LAND + 20;
			case FOREST -> this.phase() == 2 ? 116 : action.ticks;
			default -> action.ticks;
		};
		switch (a) {
			case CHARGE -> this.playSound(ModSounds.ROAR, 3.0f, 1.4f);
			case PHASE -> {
				this.playSound(ModSounds.BEAM_CHARGE, 4.0f, 0.6f);
				Cinema.bars(level, this.position(), 48, Action.PHASE.ticks);
			}
			case ROAR -> Cinema.bars(level, this.position(), 48, 64);
			case INTRO -> Cinema.bars(level, this.position(), 56, Action.SPAWN.ticks + 6);
			case BEAM, SPIN -> {
				this.playSound(ModSounds.BEAM_CHARGE, 3.0f, a == Attack.SPIN ? 0.7f : 1.0f);
				this.spinStart = this.aimYaw();
				this.spinDirection = this.random.nextBoolean() ? 1 : -1;
				this.entityData.set(BEAM_PITCH, a == Attack.SPIN ? SPIN_PITCH : 10f);
				ColossusFx.create(level, Kind.ORB, this.position().add(coreOffset(this.aimYaw())), this.aimYaw(), 1.1f, BEAM_FIRE_END + 2)
						.timer(BEAM_CHARGE_END).color(0xFFFFC8FF).anchor(this, (float) CORE_UP, (float) CORE_FORWARD).spawn();
			}
			case METEOR, VORTEX, PRISON, FOREST -> this.playSound(SoundEvents.EVOKER_PREPARE_SUMMON, 3.0f, 0.6f);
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
		if (this.held != null) {
			this.held.discard();
			this.held = null;
		}
		if (this.vortexFx != null) {
			this.vortexFx.discard();
			this.vortexFx = null;
		}
		this.globalCooldown = this.phase() == 2 ? 8 : this.phase() == 1 ? 12 : 18;
	}

	private void runAttack(ServerLevel level, LivingEntity target) {
		int t = this.attackTick++;
		switch (this.attack) {
			case SWEEP -> this.tickSweep(level, target, t);
			case STOMP -> this.tickStomp(level, target, t);
			case BARRAGE -> this.tickBarrage(level, target, t);
			case FAN -> this.tickFan(level, target, t);
			case WAVE -> this.tickFissure(level, target, t);
			case BEAM -> this.tickBeam(level, target, t);
			case SPIN -> this.tickSpin(level, t);
			case BLINK -> this.tickBlink(level, target, t);
			case CHARGE -> this.tickCharge(level, target, t);
			case SHATTER -> this.tickShatter(level, target, t);
			case PHASE -> this.tickPhaseChange(level, t);
			case ROAR -> this.tickRoar(level, t);
			case LEAP -> this.tickLeap(level, target, t);
			case METEOR -> this.tickStarfall(level, target, t);
			case VORTEX -> this.tickVortex(level, t);
			case PRISON -> this.tickPrison(level, target, t);
			case INTRO -> this.tickIntro(level, t);
			case BOULDER -> this.tickBoulder(level, target, t);
			case FOREST -> this.tickForest(level, target, t);
			default -> {
			}
		}
		if (this.attack != Attack.NONE && this.attackTick >= this.attackLength) this.endAttack();
	}

	// ------------------------------------------------------------ close combat
	private void arcStrike(ServerLevel level, float damage, double knock, boolean fromRight) {
		float yaw = this.aimYaw();
		Vec3 fwd = forward(yaw);
		for (LivingEntity p : this.victims(level, this.getBoundingBox().inflate(4.5, 1, 4.5))) {
			Vec3 to = p.position().subtract(this.position()).multiply(1, 0, 1);
			if (to.length() < 6 && to.normalize().dot(fwd) > 0.15) {
				this.strike(level, p, damage);
				p.knockback(knock, -fwd.x, -fwd.z);
				p.hurtMarked = true;
			}
		}
		// the fist scrapes the floor: a fan of crystals tears up along the arc, in the order of the swing
		for (int i = 0; i < 5; i++) {
			float off = (fromRight ? -1 : 1) * (-60 + i * 30);
			Vec3 p = this.position().add(forward(yaw + off).scale(3.4));
			this.spike(p, i, 0, 0.5f + this.random.nextFloat() * 0.15f, 30, yawBetween(p, this.position()), 22);
		}
		Cinema.shake(level, this.position(), 14, 0.35f, 8);
		this.playSound(SoundEvents.PLAYER_ATTACK_SWEEP, 2.0f, 0.5f);
		this.playSound(SoundEvents.IRON_GOLEM_ATTACK, 2.0f, 0.6f);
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
		if (t == first) this.arcStrike(level, this.dmg(10f), 1.4, true);
		if (twice && t == second) this.arcStrike(level, this.dmg(10f), 1.4, false);
	}

	private void tickStomp(ServerLevel level, LivingEntity target, int t) {
		int impact = BLEND + 17;
		if (t < impact - 6) this.turnTowards(target, 10f);
		if (t == 2) this.rune(level, this.position(), 4.5, impact - 2, RED);
		if (t != impact) return;
		this.impact(level, this.position(), 4.5, this.dmg(8f), 1.6, 0.75f);
		for (int i = 0; i <= this.phase(); i++) this.groundWave(level, this.position(), 2 + i * 11, 13, this.dmg(6f));
		this.spikeRing(this.position(), 3.8, 10, 1, 0, 0.75f, 25, 26);
		this.closeTicks = 0;
	}

	private void tickShatter(ServerLevel level, LivingEntity target, int t) {
		int first = BLEND + 13, second = BLEND + 34, slam = BLEND + 67;
		if (t < first - 4 || (t > first + 5 && t < second - 4) || (t > second + 5 && t < slam - 14)) this.turnTowards(target, 12f);
		if ((t >= first - 5 && t < first) || (t >= second - 5 && t < second)) this.lunge(target);
		if (t == first) this.arcStrike(level, this.dmg(9f), 0.8, true);
		if (t == second) this.arcStrike(level, this.dmg(9f), 0.8, false);
		if (t == second + 6) this.rune(level, this.position(), 9, slam - second - 6, RED);
		if (t == slam) {
			this.impact(level, this.position(), 9, this.dmg(12f), 2.6, 1.1f);
			this.spikeRing(this.position(), 5, 14, 2, this.dmg(7f), 0.9f, 20, 30);
			this.spikeRing(this.position(), 8.5, 20, 9, this.dmg(7f), 1.0f, 20, 30);
			this.spikeRing(this.position(), 12, 26, 16, this.dmg(7f), 1.1f, 20, 30);
			Cinema.flash(level, this.position(), 16, 0x55FFFFFF, 6);
		}
	}

	private void tickWaves(ServerLevel level) {
		// a copy: thorns can kill the boss in the middle of a hit, and its death clears the list
		for (Wave w : List.copyOf(this.waves)) {
			if (w.delay > 0) {
				w.delay--;
				continue;
			}
			double from = w.radius;
			w.radius += w.speed;
			if (w.radius > w.max) {
				this.waves.remove(w);
				continue;
			}
			for (double r = from; r < w.radius; r += 0.7) {       // the floor jumps along the front
				int steps = Math.max(8, (int) (r * Math.PI * 2 / 1.5));
				double off = this.random.nextDouble();
				for (int i = 0; i < steps; i++) {
					double a = (i + off) * Math.PI * 2 / steps;
					BlockPos b = BlockPos.containing(w.center.x + Math.cos(a) * r, w.center.y - 1, w.center.z + Math.sin(a) * r);
					if (w.popped.add(b.asLong())) this.heave(level, b, w.lift, 8);
				}
			}
			if (w.damage <= 0) continue;
			AABB box = new AABB(w.center, w.center).inflate(w.radius + 1, 2, w.radius + 1);
			for (LivingEntity e : this.victims(level, box)) {
				double dx = e.getX() - w.center.x, dz = e.getZ() - w.center.z, height = e.getY() - w.center.y;
				if (Math.abs(Math.sqrt(dx * dx + dz * dz) - w.radius) > 0.6 + e.getBbWidth() / 2) continue;
				if (height > 0.45 || height < -1.5 || !w.hit.add(e.getUUID())) continue;   // jumped over it
				this.strike(level, e, w.damage);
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
			Cinema.shake(level, this.position(), 12, 0.15f, 5);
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

	/** Fists into the floor; lanes of crystals tear outward, each crystal bigger than the last. */
	private void tickFissure(ServerLevel level, LivingEntity target, int t) {
		int impact = BLEND + 24, mark = 4;
		if (t < mark) this.turnTowards(target, 14f);
		int lines = this.phase() == 2 ? 5 : this.phase() == 1 ? 3 : 1;
		float base = this.aimYaw();
		if (t == mark) {
			for (int l = 0; l < lines; l++) {
				float yaw = base + (l - (lines - 1) / 2f) * 24;
				this.lane(level, this.position().add(forward(yaw).scale(1.5)), yaw, 16, 1.8, impact - mark, RED);
			}
			if (this.phase() == 2 && target != null) this.rune(level, target.position(), 3.2, impact - mark + 18, RED);
		}
		if (t != impact) return;
		this.impact(level, this.position().add(forward(base).scale(2)), 3.5, this.dmg(6f), 1.2, 0.9f);
		for (int l = 0; l < lines; l++) {
			float yaw = base + (l - (lines - 1) / 2f) * 24;
			for (int i = 0; i < 8; i++) {
				Vec3 p = this.position().add(forward(yaw).scale(2.5 + i * 1.9)).add(leftOf(yaw).scale((this.random.nextDouble() - 0.5) * 0.6));
				this.spike(p, i * 2, this.dmg(7f), 0.7f + i * 0.11f, 12 + this.random.nextFloat() * 10, yaw + 180, 28);
			}
		}
		if (this.phase() == 2 && target != null) {
			Vec3 c = target.position();
			this.spikeRing(c, 2.6, 9, 18, this.dmg(7f), 0.95f, -12, 30);
			this.spike(c, 18, this.dmg(7f), 1.3f, 0, 0, 30);
		}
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
			boolean seeThrough = state.is(Blocks.AMETHYST_CLUSTER) || state.is(Blocks.LARGE_AMETHYST_BUD)
					|| state.is(Blocks.MEDIUM_AMETHYST_BUD) || state.is(Blocks.SMALL_AMETHYST_BUD) || state.is(Blocks.BARRIER);
			if (!seeThrough) return from.distanceTo(hit.getLocation());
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

	/** Where a beam hits the floor it leaves a trail of crystals. */
	private void scorch(ServerLevel level, Vec3 end, int t, float damage) {
		if (t % 3 != 0) return;
		this.spike(end, 0, damage, 0.42f + this.random.nextFloat() * 0.2f, this.random.nextFloat() * 25, this.random.nextFloat() * 360, 26);
		this.heave(level, BlockPos.containing(end.x, end.y - 0.5, end.z), 0.2f, 6);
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
			if (t % 10 == 0) Cinema.shake(level, this.position(), 16, 0.12f + t / (float) BEAM_CHARGE_END * 0.15f, 12);
			if (t == BEAM_CHARGE_END - 8) this.playSound(SoundEvents.BEACON_ACTIVATE, 3.0f, 1.8f);
			return;
		}
		int ft = t - BEAM_CHARGE_END;
		if (ft == 0) {
			Cinema.flash(level, this.position(), 28, 0x66C060FF, 7);
			Cinema.shake(level, this.position(), 24, 0.55f, 10);
			this.playSound(SoundEvents.WARDEN_SONIC_BOOM, 2.0f, 1.6f);
		}
		if (ft % 20 == 0) this.playSound(ModSounds.BEAM_LOOP, 3.0f, 1.0f);
		if (ft % 10 == 5) Cinema.shake(level, this.position(), 18, 0.2f, 12);
		Vec3 end = core.add(dir.scale(len));
		if (ft % 4 == 0) Abilities.fx(level, ParticleTypes.END_ROD, end.x, end.y, end.z, 4, 0.25, 0.25, 0.25, 0.08);
		if (ft % 5 == 0) {
			for (LivingEntity p : this.victims(level, new AABB(core, end).inflate(1.0))) {
				AABB body = p.getBoundingBox().inflate(0.35);
				if (body.contains(core) || body.clip(core, end).isPresent()) this.burn(level, p, this.dmg(3.5f));
			}
		}
		if (len < BEAM_RANGE - 0.5) this.scorch(level, end, ft, this.phase() >= 1 ? this.dmg(5f) : 0);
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
			if (t == BLEND + 8) {       // where it starts and which way it will sweep
				for (float off : offsets) this.lane(level, this.position().add(forward(yaw + off).scale(2)), yaw + off, 13, 1.4, BEAM_CHARGE_END - t, RED);
				this.lane(level, this.position().add(forward(yaw + 40 * this.spinDirection).scale(4)), yaw + 40 * this.spinDirection, 8, 0.8, BEAM_CHARGE_END - t, VIOLET);
			}
			if (t % 10 == 0) Cinema.shake(level, this.position(), 16, 0.15f, 12);
			return;
		}
		int ft = t - BEAM_CHARGE_END;
		if (ft == 0) {
			Cinema.flash(level, this.position(), 28, 0x66C060FF, 7);
			this.playSound(SoundEvents.WARDEN_SONIC_BOOM, 2.0f, 1.3f);
		}
		if (ft % 20 == 0) this.playSound(ModSounds.BEAM_LOOP, 3.0f, 0.8f);
		if (ft % 10 == 5) Cinema.shake(level, this.position(), 20, 0.25f, 12);
		for (int i = 0; i < offsets.length; i++) {
			Vec3 dir = Vec3.directionFromRotation(SPIN_PITCH, yaw + offsets[i]);
			Vec3 end = core.add(dir.scale(lengths[i]));
			if (lengths[i] < BEAM_RANGE - 0.5) this.scorch(level, end, ft, 0);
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

	/** Bursts into crystal fragments and reforms behind the target, swinging. */
	private void tickBlink(ServerLevel level, LivingEntity target, int t) {
		int jump = Action.WINDUP.ticks - 2, hit = Action.WINDUP.ticks + BLEND + 13;
		if (t == 1) this.playSound(ModSounds.DASH, 2.5f, 0.8f);
		if (t < jump) this.turnTowards(target, 20f);
		if (t == jump && target != null) {
			Vec3 from = this.position();
			float facing = target.getYRot();
			for (float off : new float[] {180, 135, -135, 90, -90, 0}) {
				Vec3 p = target.position().add(forward(facing + off).scale(3.6));
				Vec3 spot = this.standingSpot(level, p.x, target.getY(), p.z);
				if (spot == null) continue;
				this.debris(level, from.add(0, 2.5, 0), 10, 0.45, 0.55f);
				this.teleportTo(spot.x, spot.y, spot.z);
				this.spikeRing(spot, 2.4, 7, 0, 0, 0.6f, 35, 20);
				ColossusFx.create(level, Kind.RING, floor(level, spot), 0, 0.8f, 10).length(5).color(VIOLET).spawn();
				Cinema.shake(level, spot, 14, 0.45f, 8);
				this.playSound(ModSounds.DASH, 2.5f, 1.3f);
				this.playSound(SoundEvents.AMETHYST_BLOCK_RESONATE, 3.0f, 0.6f);
				break;
			}
			this.aimAt(this.yawTo(target.position()));
		}
		if (t == Action.WINDUP.ticks) this.play(Action.SWEEP);
		if (t > Action.WINDUP.ticks && t < hit - 6) this.turnTowards(target, 14f);
		if (t == hit) this.arcStrike(level, this.dmg(11f), 1.5, true);
	}

	private void tickCharge(ServerLevel level, LivingEntity target, int t) {
		int lock = BLEND + 12, go = Action.WINDUP.ticks, stop = go + 18;
		if (t < lock) this.turnTowards(target, 15f);
		if (t == lock) this.lane(level, this.position().add(forward(this.aimYaw()).scale(1.5)), this.aimYaw(), 18, 3, go - lock, RED);
		if (t == go) {
			this.chargeDir = forward(this.aimYaw());
			this.chargeHit.clear();
			Cinema.shake(level, this.position(), 18, 0.4f, 10);
		}
		if (t < go || t >= stop || this.chargeDir == null) return;
		if (!this.inArena(this.position().add(this.chargeDir.scale(1.5)))) {   // pull up at the edge of the arena
			this.chargeDir = null;
			this.setDeltaMovement(0, this.getDeltaMovement().y, 0);
			return;
		}
		this.setDeltaMovement(this.chargeDir.x * 1.0, this.getDeltaMovement().y, this.chargeDir.z * 1.0);
		Vec3 back = this.position().subtract(this.chargeDir.scale(2.2));
		if (t % 2 == 0) this.spike(back, 0, 0, 0.6f + this.random.nextFloat() * 0.25f, 28, yawBetween(back, this.position()) + 180, 20);
		Vec3 side = leftOf(this.aimYaw()).scale(1.8);
		this.heave(level, BlockPos.containing(back.x + side.x, this.getY() - 1, back.z + side.z), 0.35f, 8);
		this.heave(level, BlockPos.containing(back.x - side.x, this.getY() - 1, back.z - side.z), 0.35f, 8);
		if (t % 4 == 0) Cinema.shake(level, this.position(), 12, 0.25f, 6);
		for (LivingEntity p : this.victims(level, this.getBoundingBox().inflate(0.9))) {
			if (!this.chargeHit.add(p.getUUID())) continue;
			this.strike(level, p, this.dmg(12f));
			shove(p, this.chargeDir.x * 2.4, 0.7, this.chargeDir.z * 2.4);
			this.playSound(SoundEvents.PLAYER_ATTACK_KNOCKBACK, 2.0f, 0.5f);
		}
		if (t > go + 2 && this.horizontalCollision) {      // rammed a wall or a pillar: stunned, hit it now
			Vec3 at = this.position().add(this.chargeDir.scale(1.5));
			this.impact(level, at, 4.5, this.dmg(6f), 1.5, 1.2f);
			this.debris(level, at.add(0, 2, 0), 12, 0.5, 0.6f);
			this.playSound(SoundEvents.ANVIL_LAND, 2.0f, 0.5f);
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
					Vec3 spot = this.standingSpot(level, p.x, want.y, p.z);
					if (spot != null) {
						this.leapTo = spot;
						break;
					}
				}
				this.aimAt(this.yawTo(this.leapTo));
			}
			this.rune(level, this.leapTo, 5, LEAP_LAND - LEAP_START, RED);
			this.debris(level, this.position().add(0, 0.5, 0), 6, 0.35, 0.5f);
			Cinema.shake(level, this.position(), 16, 0.45f, 8);
			this.playSound(ModSounds.DASH, 3.0f, 0.6f);
		}
		if (this.leapTo == null) return;
		if (t >= LEAP_START && t < LEAP_LAND) {
			double f = (t - LEAP_START + 1) / (double) (LEAP_LAND - LEAP_START);
			Vec3 next = this.leapFrom.lerp(this.leapTo, f).add(0, 36 * f * (1 - f), 0);
			this.setDeltaMovement(next.subtract(this.position()));
			this.resetFallDistance();
		}
		if (t == LEAP_LAND) {
			this.setDeltaMovement(Vec3.ZERO);
			this.impact(level, this.position(), 5, this.dmg(11f), 1.8, 1.25f);
			this.groundWave(level, this.position(), 3, 14, this.dmg(6f));
			if (this.phase() >= 1) this.groundWave(level, this.position(), 15, 14, this.dmg(6f));
			this.spikeRing(this.position(), 5.5, 14, 2, 0, 0.9f, 32, 30);
			this.debris(level, this.position().add(0, 0.5, 0), 10, 0.5, 0.6f);
			Cinema.flash(level, this.position(), 12, 0x40FFFFFF, 5);
			this.playSound(SoundEvents.GENERIC_EXPLODE.value(), 3.0f, 0.5f);
		}
	}

	@Override
	public boolean causeFallDamage(double fallDistance, float damageModifier, DamageSource source) {
		return false;
	}

	// ------------------------------------------------------------ falling crystal masses
	/** Calls giant crystals down from the sky onto every runed circle. */
	private void tickStarfall(ServerLevel level, LivingEntity target, int t) {
		this.turnTowards(target, 8f);
		int first = BLEND + 14;
		if (t == first) Cinema.shake(level, this.position(), 30, 0.3f, 50);
		if (t < first || (t - first) % 14 != 0 || t > first + 28) return;
		List<LivingEntity> near = this.victims(level, this.getBoundingBox().inflate(28, 8, 28));
		for (int i = 0; i < Math.min(4, near.size()); i++) {
			LivingEntity v = near.get(i);
			this.callMeteor(level, v.position());
			int extra = this.phase() == 2 ? 4 : this.phase() == 1 ? 3 : 2;
			for (int k = 0; k < extra; k++) {
				double a = this.random.nextDouble() * Math.PI * 2, r = 3.5 + this.random.nextDouble() * 5;
				this.callMeteor(level, v.position().add(Math.cos(a) * r, 0, Math.sin(a) * r));
			}
		}
		this.playSound(SoundEvents.BEACON_POWER_SELECT, 3.0f, 1.6f);
	}

	private void callMeteor(ServerLevel level, Vec3 near) {
		Vec3 at = floor(level, near);
		this.falling.add(new Falling(at, METEOR_FALL, false));
		this.rune(level, at, 2.6, METEOR_FALL, RED);
		double a = this.random.nextDouble() * Math.PI * 2;
		Vec3 from = at.add(Math.cos(a) * 6, 24, Math.sin(a) * 6);
		ColossusFx.create(level, Kind.METEOR, from, this.random.nextFloat() * 360, 1.25f + this.random.nextFloat() * 0.35f, METEOR_FALL)
				.motion(at.add(0, 0.8, 0).subtract(from).scale(1.0 / METEOR_FALL), 0).spawn();
	}

	private void tickFalling(ServerLevel level) {
		for (Falling f : List.copyOf(this.falling)) {
			if (f.ticks == 8 && !f.boulder) this.sound(level, f.at, SoundEvents.TRIDENT_THUNDER.value(), 0.8f, 1.8f);
			if (--f.ticks > 0) continue;
			this.falling.remove(f);
			Vec3 at = f.at;
			double radius = f.boulder ? 3.2 : 2.6;
			for (LivingEntity v : this.victims(level, new AABB(at, at).inflate(radius, 2.5, radius))) {
				if (v.position().distanceTo(at) > radius + 0.6) continue;
				this.strike(level, v, this.dmg(f.boulder ? 10f : 9f));
				Vec3 away = flatDirection(at, v.position());
				shove(v, away.x * 0.8, 0.6, away.z * 0.8);
			}
			ColossusFx.create(level, Kind.RING, at, 0, 0.9f, 11).length((float) radius + 2).color(PALE).spawn();
			this.waves.add(new Wave(at, 0, 0.9, radius + 1.5, 0, 0.5f));
			this.debris(level, at.add(0, 0.6, 0), f.boulder ? 9 : 5, 0.45, 0.55f);
			this.spike(at, 0, 0, f.boulder ? 1.25f : 1.0f, this.random.nextFloat() * 15, this.random.nextFloat() * 360, 30);
			Cinema.shake(level, at, 18, f.boulder ? 0.8f : 0.6f, 10);
			level.playSound(null, at.x, at.y, at.z, SoundEvents.GENERIC_EXPLODE.value(), SoundSource.HOSTILE, 1.6f, 0.75f);
			level.playSound(null, at.x, at.y, at.z, SoundEvents.AMETHYST_BLOCK_BREAK, SoundSource.HOSTILE, 2.5f, 0.6f);
			if (f.boulder) {                                   // the boulder bursts into a ring of shards
				for (int i = 0; i < 10; i++) {
					float a = i * 36f + this.random.nextFloat() * 10;
					CrystalShard.fire(level, this, at.add(0, 1.0, 0).add(forward(a).scale(1.2)), forward(a).add(0, 0.05, 0), 0.6, this.dmg(4f), null);
				}
			}
		}
	}

	/** Tears a crystal boulder out of the floor, lifts it over its head and throws it at the target. */
	private void tickBoulder(ServerLevel level, LivingEntity target, int t) {
		int grab = BLEND + 9, lift = BLEND + 19, toss = BLEND + 36;
		if (t < toss - 2) this.turnTowards(target, 10f);
		float yaw = this.aimYaw();
		if (t == grab) {
			Vec3 p = this.position().add(forward(yaw).scale(2.6));
			this.spike(p, 0, 0, 1.25f, 0, yaw, 12);
			this.waves.add(new Wave(floor(level, p), 0, 0.8, 3.5, 0, 0.5f));
			Cinema.shake(level, this.position(), 16, 0.5f, 10);
			this.playSound(SoundEvents.GENERIC_EXPLODE.value(), 1.4f, 0.8f);
		}
		if (t == lift) {
			this.held = ColossusFx.create(level, Kind.METEOR, this.position().add(0, 7.0, 0), yaw, 1.3f, toss - lift + 6)
					.anchor(this, 7.0f, 0.3f).spawn();
			this.playSound(SoundEvents.AMETHYST_BLOCK_RESONATE, 3.0f, 0.5f);
		}
		if (t == toss) {
			Vec3 from = this.position().add(forward(yaw).scale(0.3)).add(0, 7.0, 0);
			if (this.held != null) {
				this.held.discard();
				this.held = null;
			}
			Vec3 aim = target != null ? target.position().add(target.getDeltaMovement().multiply(BOULDER_FLIGHT * 0.5, 0, BOULDER_FLIGHT * 0.5))
					: this.position().add(forward(yaw).scale(12));
			Vec3 at = floor(level, aim);
			Vec3 d = at.add(0, 0.8, 0).subtract(from);
			int n = BOULDER_FLIGHT;
			Vec3 v = new Vec3(d.x / n, (d.y + BOULDER_GRAVITY * n * (n - 1) / 2.0) / n, d.z / n);
			ColossusFx.create(level, Kind.METEOR, from, yaw, 1.3f, n).motion(v, BOULDER_GRAVITY).spawn();
			this.falling.add(new Falling(at, n, true));
			this.rune(level, at, 3.2, n, RED);
			Cinema.shake(level, this.position(), 16, 0.35f, 8);
			this.playSound(SoundEvents.PLAYER_ATTACK_SWEEP, 3.0f, 0.4f);
			this.playSound(ModSounds.DASH, 3.0f, 0.5f);
		}
	}

	// ------------------------------------------------------------ resonance vortex
	/** A ring of giant crystals circles in and drags everyone with it, then bursts. Run out between the pulls. */
	private void tickVortex(ServerLevel level, int t) {
		int nova = BLEND + 62, start = BLEND + 12;
		Vec3 core = this.position().add(coreOffset(this.aimYaw()));
		if (t == start) {
			this.vortexFx = ColossusFx.create(level, Kind.VORTEX, this.position(), 0, 1.4f, nova - start + 2).timer(nova - start).spawn();
			this.rune(level, this.position(), 7, nova - start, RED);
		}
		if (t >= BLEND + 16 && t <= BLEND + 46 && (t - (BLEND + 16)) % 10 == 0) {
			for (LivingEntity v : this.victims(level, this.getBoundingBox().inflate(18, 6, 18))) {
				if (this.distanceTo(v) < 3.5) continue;
				Vec3 in = flatDirection(v.position(), this.position());
				v.setDeltaMovement(in.x * 0.75, 0.3, in.z * 0.75);
				v.hurtMarked = true;
			}
			Cinema.shake(level, this.position(), 22, 0.35f, 8);
			this.playSound(SoundEvents.WARDEN_HEARTBEAT, 4.0f, 1.4f);
			this.playSound(ModSounds.BEAM_CHARGE, 2.0f, 1.6f);
		}
		if (t == nova) {
			if (this.vortexFx != null) {
				this.vortexFx.discard();
				this.vortexFx = null;
			}
			this.impact(level, this.position(), 7, this.dmg(13f), 2.4, 1.15f);
			this.debris(level, core, 16, 0.6, 0.7f);
			this.spikeRing(this.position(), 3, 8, 0, 0, 0.9f, 40, 24);
			Cinema.flash(level, this.position(), 20, 0x66C060FF, 8);
			if (this.phase() >= 1) this.groundWave(level, this.position(), 8, 14, this.dmg(6f));
		}
	}

	// ------------------------------------------------------------ crystal cage
	/** Walls in the target with giant crystals and one gap, then impales the middle. */
	private void tickPrison(ServerLevel level, LivingEntity target, int t) {
		this.turnTowards(target, 10f);
		int rise = BLEND + 10, impale = BLEND + 42;
		if (t == rise && target != null) {
			this.cage = target.blockPosition();
			Vec3 mid = Vec3.atBottomCenterOf(this.cage);
			List<Direction> sides = new ArrayList<>();
			Direction.Plane.HORIZONTAL.forEach(sides::add);
			Vec3 toBoss = flatDirection(target.position(), this.position());
			sides.removeIf(d -> d.getStepX() * toBoss.x + d.getStepZ() * toBoss.z > 0.7);
			Direction gap = sides.get(this.random.nextInt(sides.size()));
			int life = impale - rise + 26;
			for (int dx = -2; dx <= 2; dx++) {
				for (int dz = -2; dz <= 2; dz++) {
					if (Math.max(Math.abs(dx), Math.abs(dz)) != 2 || (Math.abs(dx) == 2 && Math.abs(dz) == 2)) continue;
					if (dx == gap.getStepX() * 2 && dz == gap.getStepZ() * 2) continue;
					for (int dy = 0; dy < 3; dy++) {
						BlockPos p = this.cage.offset(dx, dy, dz);
						if (level.getEntitiesOfClass(LivingEntity.class, new AABB(p)).isEmpty()) this.hazards.barrier(level, p, life);
					}
					Vec3 p = mid.add(dx, 0, dz);
					this.spike(p, Math.abs(dx + dz) % 3, 0, 1.25f + this.random.nextFloat() * 0.2f, -10, yawBetween(p, mid), life);
				}
			}
			Vec3 out = Vec3.atBottomCenterOf(this.cage.relative(gap, 2));
			this.lane(level, mid, yawBetween(mid, out), 3.2, 1, impale - rise, VIOLET);
			this.rune(level, mid, 1.7, impale - rise, RED);
			Cinema.shake(level, mid, 14, 0.6f, 10);
			this.playSound(ModSounds.CRYSTAL_GROW, 3.0f, 0.5f);
		}
		if (this.cage == null || t != impale) return;
		Vec3 mid = Vec3.atBottomCenterOf(this.cage);
		this.spike(mid, 0, this.dmg(11f), 1.9f, 0, 0, 24);
		Cinema.shake(level, mid, 16, 0.8f, 10);
		level.playSound(null, mid.x, mid.y, mid.z, SoundEvents.AMETHYST_BLOCK_BREAK, SoundSource.HOSTILE, 3.0f, 0.5f);
	}

	// ------------------------------------------------------------ crystal forest
	/** Fists in the floor; a chessboard of crystals erupts across the arena, one colour of squares at a time. */
	private void tickForest(ServerLevel level, LivingEntity target, int t) {
		int fists = BLEND + 16;
		if (t < fists) this.turnTowards(target, 10f);
		if (t == fists) {
			this.impact(level, this.position().add(forward(this.aimYaw()).scale(2)), 3, this.dmg(5f), 1.0, 0.8f);
			Cinema.shake(level, this.position(), 30, 0.3f, 70);
		}
		int[] waves = this.phase() == 2 ? new int[] {fists + 2, fists + 32, fists + 62} : new int[] {fists + 2, fists + 32};
		for (int w = 0; w < waves.length; w++) {
			if (t == waves[w]) this.forestWave(level, target, w % 2);
		}
	}

	private void forestWave(ServerLevel level, LivingEntity target, int parity) {
		Vec3 c = this.center != null ? Vec3.atBottomCenterOf(this.center.above()) : this.position();
		if (target != null && target.position().distanceTo(c) > 12) c = target.position();
		int cell = 4, warn = 24;
		int cx0 = Mth.floor(c.x / cell), cz0 = Mth.floor(c.z / cell);
		for (int i = -3; i <= 3; i++) {
			for (int j = -3; j <= 3; j++) {
				if (Math.floorMod(cx0 + i + cz0 + j, 2) != parity) continue;
				Vec3 p = new Vec3((cx0 + i + 0.5) * cell, c.y, (cz0 + j + 0.5) * cell);
				if (p.distanceTo(c) > 13 || p.distanceTo(this.position()) < 3 || !this.inArena(p)) continue;
				this.rune(level, p, 1.9, warn, RED);
				this.spike(p, warn, this.dmg(9f), 1.15f + this.random.nextFloat() * 0.2f, this.random.nextFloat() * 12, this.random.nextFloat() * 360, 26);
			}
		}
		this.playSound(SoundEvents.AMETHYST_BLOCK_RESONATE, 4.0f, 0.5f + parity * 0.2f);
	}

	// ------------------------------------------------------------ awakening and phase changes
	/** The boss rises out of the floor (the spawn animation) behind a ring of crystals and roars. */
	private void tickIntro(ServerLevel level, int t) {
		if (t == 0) {
			this.groundWave(level, this.position(), 0, 10, 0);
			this.debris(level, this.position().add(0, 0.5, 0), 10, 0.45, 0.6f);
		}
		if (t < BLEND + 88 && t % 12 == 0) Cinema.shake(level, this.position(), 40, 0.22f + t / 400f, 14);
		if (t == BLEND + 30) this.spikeRing(this.position(), 4, 8, 0, 0, 1.0f, 20, 70);
		if (t == BLEND + 60) this.playSound(ModSounds.BEAM_CHARGE, 4.0f, 0.5f);
		if (t == BLEND + 88) {
			this.playSound(ModSounds.ROAR, 5.0f, 0.9f);
			this.playSound(SoundEvents.ENDER_DRAGON_GROWL, 3.0f, 0.6f);
			Cinema.flash(level, this.position(), 48, 0x70C060FF, 12);
			Cinema.shake(level, this.position(), 48, 1.0f, 24);
			ColossusFx.create(level, Kind.RING, floor(level, this.position()), 0, 1.6f, 16).length(16).color(VIOLET).spawn();
			this.spikeRing(this.position(), 7, 12, 0, 0, 1.1f, 25, 40);
			this.spikeRing(this.position(), 11, 16, 6, 0, 1.25f, 25, 40);
			this.groundWave(level, this.position(), 0, 16, 0);
		}
	}

	private void tickRoar(ServerLevel level, int t) {
		if (t == BLEND + 12) {
			this.playSound(ModSounds.ROAR, 5.0f, 1.0f);
			Cinema.flash(level, this.position(), 40, 0x60C060FF, 10);
			this.impact(level, this.position(), 9, 6f, 2.8, 1.0f);
			this.spikeRing(this.position(), 6, 12, 2, 0, 1.0f, 25, 34);
		}
		if (t == BLEND + 24) this.raisePylons(level);
	}

	private void tickPhaseChange(ServerLevel level, int t) {
		int roar = Action.STAGGER.ticks + BLEND + 12;
		if (t < roar && t % 8 == 0) Cinema.shake(level, this.position(), 30, 0.25f, 10);
		if (t == Action.STAGGER.ticks / 2) this.debris(level, this.position().add(0, 3, 0), 8, 0.4, 0.5f);
		if (t != roar) return;
		this.playSound(SoundEvents.LIGHTNING_BOLT_THUNDER, 5.0f, 0.7f);
		this.playSound(ModSounds.ROAR, 5.0f, 0.7f);
		Cinema.flash(level, this.position(), 48, 0x99FFFFFF, 14);
		this.impact(level, this.position(), 11, 6f, 3.0, 1.35f);
		ColossusFx.create(level, Kind.RING, floor(level, this.position()), 0, 1.8f, 18).length(16).color(VIOLET).spawn();
		for (int i = 0; i < 6; i++) {
			double a = i * Math.PI / 3;
			var bolt = EntityType.LIGHTNING_BOLT.create(level, EntitySpawnReason.TRIGGERED);
			if (bolt != null) {
				bolt.setPos(this.getX() + Math.cos(a) * 7, this.getY(), this.getZ() + Math.sin(a) * 7);
				bolt.setVisualOnly(true);
				level.addFreshEntity(bolt);
			}
		}
		this.spikeRing(this.position(), 6, 12, 0, 0, 1.0f, 25, 34);
		this.spikeRing(this.position(), 9, 16, 5, 0, 1.15f, 25, 34);
		this.spikeRing(this.position(), 12, 20, 10, 0, 1.3f, 25, 34);
		this.debris(level, this.position().add(0, 3, 0), 14, 0.55, 0.6f);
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
		for (int i = 0; i < 4; i++) {
			double a = Math.PI / 4 + Math.PI / 2 * i;
			BlockPos base = BlockPos.containing(c.getX() + 0.5 + Math.cos(a) * 8, c.getY(), c.getZ() + 0.5 + Math.sin(a) * 8);
			if (!level.getBlockState(base).isAir()) base = base.above();
			level.setBlock(base, Blocks.AMETHYST_BLOCK.defaultBlockState(), Block.UPDATE_ALL);
			level.setBlock(base.above(), Blocks.BUDDING_AMETHYST.defaultBlockState(), Block.UPDATE_ALL);
			level.setBlock(base.above(2), Blocks.AMETHYST_CLUSTER.defaultBlockState().setValue(BlockStateProperties.FACING, Direction.UP), Block.UPDATE_ALL);
			this.pylons.add(base);
			Vec3 p = Vec3.atBottomCenterOf(base);
			this.spikeRing(p, 1.6, 5, 0, 0, 0.8f, 30, 26);
			this.waves.add(new Wave(floor(level, p), 0, 0.8, 4, 0, 0.5f));
		}
		Cinema.shake(level, this.position(), 32, 0.7f, 14);
		this.syncPylons();
		this.playSound(SoundEvents.BEACON_POWER_SELECT, 4.0f, 0.5f);
	}

	private void syncPylons() {
		for (int i = 0; i < PYLON.length; i++) this.entityData.set(PYLON[i], i < this.pylons.size() ? Optional.of(this.pylons.get(i)) : Optional.empty());
	}

	private boolean pylonStanding(ServerLevel level, BlockPos p) {
		return level.getBlockState(p).is(Blocks.AMETHYST_BLOCK) || level.getBlockState(p.above()).is(Blocks.BUDDING_AMETHYST);
	}

	private void tickPylons(ServerLevel level) {
		if (this.pylons.isEmpty()) return;
		int before = this.pylons.size();
		this.pylons.removeIf(p -> !this.pylonStanding(level, p));
		if (this.pylons.size() != before) {
			this.syncPylons();
			Cinema.shake(level, this.position(), 30, 0.4f, 8);
		}
		if (this.pylons.isEmpty()) {
			this.playSound(SoundEvents.AMETHYST_BLOCK_BREAK, 4.0f, 0.4f);
			Cinema.flash(level, this.position(), 40, 0x50FFD080, 8);
			Abilities.announce(level, this, Component.translatable("boss.overworld_reborn.shield_broken").withStyle(ChatFormatting.GOLD));
			return;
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
		this.syncPylons();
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
		output.putBoolean("Awakened", this.awakened);
		if (this.center != null) output.store("ArenaCenter", BlockPos.CODEC, this.center);
		output.store("Pylons", BlockPos.CODEC.listOf(), this.pylons);
		output.store("Barriers", BlockPos.CODEC.listOf(), this.hazards.barrierPositions());
	}

	@Override
	protected void readAdditionalSaveData(ValueInput input) {
		super.readAdditionalSaveData(input);
		int phase = input.getIntOr("ColossusPhase", 0);
		this.entityData.set(PHASE, (byte) phase);
		if (phase > 0) this.restoreEnraged(phase == 2 ? BossEvent.BossBarColor.WHITE : BossEvent.BossBarColor.RED);
		this.pylonsPending = input.getBooleanOr("PylonsPending", false);
		this.awakened = input.getBooleanOr("Awakened", phase > 0);
		this.center = input.read("ArenaCenter", BlockPos.CODEC).orElse(null);
		this.pylons.clear();
		input.read("Pylons", BlockPos.CODEC.listOf()).ifPresent(this.pylons::addAll);
		input.read("Barriers", BlockPos.CODEC.listOf()).ifPresent(this.hazards::restore);
		this.syncPylons();
	}

	// ------------------------------------------------------------ damage, hurt and death
	@Override
	public boolean hurtServer(ServerLevel level, DamageSource source, float amount) {
		if (!this.pylons.isEmpty()) amount *= 0.2f;
		boolean hurt = super.hurtServer(level, source, amount);
		if (hurt && this.hurtAnimCooldown <= 0 && !this.isDeadOrDying()) {
			this.hurtAnimCooldown = 10;
			if (this.attack == Attack.NONE && !this.isStaggered()) this.triggerAnim("flinch", "hurt");
			this.playSound(ModSounds.HURT, 1.6f, 0.9f + this.random.nextFloat() * 0.2f);
			if (!this.pylons.isEmpty()) this.playSound(SoundEvents.AMETHYST_BLOCK_HIT, 2.0f, 0.6f);
		}
		return hurt;
	}

	@Override
	protected void onStagger(ServerLevel level) {
		if (!this.interruptible()) return;
		if (this.attack != Attack.NONE) this.endAttack();
		this.play(Action.STAGGER);
		this.staggerAnimTicks = Action.STAGGER.ticks;
		this.debris(level, this.position().add(0, 3, 0), 6, 0.35, 0.45f);
		Cinema.shake(level, this.position(), 16, 0.4f, 8);
	}

	@Override
	protected SoundEvent getDeathSound() {
		return ModSounds.DEATH;
	}

	/** Takes everything the fight put into the world with it. */
	private void cleanUp(ServerLevel level) {
		this.hazards.clear(level);
		this.removePylons(level);
		this.waves.clear();
		this.falling.clear();
		if (this.held != null) this.held.discard();
		if (this.vortexFx != null) this.vortexFx.discard();
		this.held = null;
		this.vortexFx = null;
	}

	@Override
	public void die(DamageSource source) {
		super.die(source);
		if (this.level() instanceof ServerLevel level && this.isDeadOrDying()) {
			if (this.attack != Attack.NONE) this.endAttack();
			this.cleanUp(level);
			Cinema.bars(level, this.position(), 56, BLEND + 112);
			Cinema.shake(level, this.position(), 40, 0.6f, 20);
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
		if (!(this.level() instanceof ServerLevel level)) return;
		int end = BLEND + 104;
		if (this.deathTime % 8 == 0 && this.deathTime < end) {      // it cracks apart while it falls
			this.debris(level, this.position().add(0, 2 + this.random.nextDouble() * 2, 0), 2 + this.deathTime / 30, 0.35, 0.5f);
			this.playSound(SoundEvents.AMETHYST_CLUSTER_BREAK, 2.0f, 0.5f + this.deathTime / 120f);
		}
		if (this.deathTime % 12 == 0 && this.deathTime < end) Cinema.shake(level, this.position(), 40, 0.2f + this.deathTime / 160f, 14);
		if (this.deathTime == end - 30) this.playSound(ModSounds.BEAM_CHARGE, 4.0f, 0.4f);
		if (this.deathTime >= end && !this.isRemoved()) {      // the whole death animation, then it shatters
			Vec3 body = this.position().add(0, 1.5, 0);
			this.debris(level, body, 26, 0.75, 0.75f);
			ColossusFx.create(level, Kind.RING, floor(level, this.position()), 0, 1.8f, 18).length(15).color(PALE).spawn();
			this.heaveBudget = 60;
			this.waves.add(new Wave(floor(level, this.position()), 0, 1.0, 6, 0, 0.5f));
			for (int i = 0; i < 5; i++) this.tickWaves(level);
			Cinema.flash(level, this.position(), 56, 0xCCFFFFFF, 18);
			Cinema.shake(level, this.position(), 56, 1.4f, 26);
			Abilities.fx(level, ParticleTypes.EXPLOSION_EMITTER, this.getX(), this.getY() + 2, this.getZ(), 1, 0, 0, 0, 0);
			this.playSound(SoundEvents.AMETHYST_BLOCK_BREAK, 5.0f, 0.3f);
			this.playSound(SoundEvents.GENERIC_EXPLODE.value(), 4.0f, 0.5f);
			level.broadcastEntityEvent(this, (byte) 60);
			this.remove(Entity.RemovalReason.KILLED);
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
