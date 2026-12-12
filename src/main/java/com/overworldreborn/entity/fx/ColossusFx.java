package com.overworldreborn.entity.fx;

import org.joml.Vector3f;
import org.joml.Vector3fc;

import net.minecraft.network.syncher.EntityDataAccessor;
import net.minecraft.network.syncher.EntityDataSerializers;
import net.minecraft.network.syncher.SynchedEntityData;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.util.Mth;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.storage.ValueInput;
import net.minecraft.world.level.storage.ValueOutput;
import net.minecraft.world.phys.Vec3;
import software.bernie.geckolib.animatable.GeoEntity;
import software.bernie.geckolib.animatable.instance.AnimatableInstanceCache;
import software.bernie.geckolib.animatable.manager.AnimatableManager;
import software.bernie.geckolib.animation.AnimationController;
import software.bernie.geckolib.animation.RawAnimation;
import software.bernie.geckolib.animation.object.PlayState;
import software.bernie.geckolib.util.GeckoLibUtil;

/**
 * A short-lived 3D effect: a crystal bursting from the floor, a falling crystal mass, a rune on the floor, a
 * shockwave wall. It is spawned once by the server and then animates on its own on every client (motion included),
 * so nothing has to be sent after the spawn. Never saved, never collides, cannot be hit.
 */
public class ColossusFx extends Entity implements GeoEntity {
	public enum Kind {
		SPIKE("fx_spike", true), METEOR("fx_meteor", true), CHUNK("fx_chunk", true), VORTEX("fx_vortex", true),
		ORB("fx_orb", false), RUNE("fx_rune", false), LINE("fx_line", false), RING("fx_ring", false);

		public final String model;
		/** Opaque crystals with a glow layer, or flat translucent light. */
		public final boolean solid;

		Kind(String model, boolean solid) {
			this.model = model;
			this.solid = solid;
		}
	}

	/** Danger (red), resonance (violet) and a pale crystal white, as ARGB tints for the flat effects. */
	public static final int RED = 0xFFFF2A55, VIOLET = 0xFFB04CFF, PALE = 0xFFF0D8FF;
	/** Spikes start to shatter this many ticks before they disappear. */
	public static final int SHATTER_TICKS = 10;

	private static final EntityDataAccessor<Byte> KIND = SynchedEntityData.defineId(ColossusFx.class, EntityDataSerializers.BYTE);
	private static final EntityDataAccessor<Float> SIZE = SynchedEntityData.defineId(ColossusFx.class, EntityDataSerializers.FLOAT);
	private static final EntityDataAccessor<Float> LENGTH = SynchedEntityData.defineId(ColossusFx.class, EntityDataSerializers.FLOAT);
	private static final EntityDataAccessor<Integer> TIMER = SynchedEntityData.defineId(ColossusFx.class, EntityDataSerializers.INT);
	private static final EntityDataAccessor<Integer> LIFE = SynchedEntityData.defineId(ColossusFx.class, EntityDataSerializers.INT);
	private static final EntityDataAccessor<Float> TILT = SynchedEntityData.defineId(ColossusFx.class, EntityDataSerializers.FLOAT);
	private static final EntityDataAccessor<Integer> COLOR = SynchedEntityData.defineId(ColossusFx.class, EntityDataSerializers.INT);
	private static final EntityDataAccessor<Integer> ANCHOR = SynchedEntityData.defineId(ColossusFx.class, EntityDataSerializers.INT);
	private static final EntityDataAccessor<Vector3fc> ANCHOR_OFFSET = SynchedEntityData.defineId(ColossusFx.class, EntityDataSerializers.VECTOR3);
	private static final EntityDataAccessor<Vector3fc> MOTION = SynchedEntityData.defineId(ColossusFx.class, EntityDataSerializers.VECTOR3);
	private static final EntityDataAccessor<Float> GRAVITY = SynchedEntityData.defineId(ColossusFx.class, EntityDataSerializers.FLOAT);

	private final AnimatableInstanceCache cache = GeckoLibUtil.createInstanceCache(this);
	private Vec3 motion;
	private int age;

	public ColossusFx(EntityType<? extends ColossusFx> type, Level level) {
		super(type, level);
		this.noPhysics = true;
		this.setNoGravity(true);
	}

	// ------------------------------------------------------------------ spawning (server)
	/** Creates an effect; set it up with the chained setters and finish with {@link #spawn()}. */
	public static ColossusFx create(ServerLevel level, Kind kind, Vec3 at, float yaw, float size, int life) {
		ColossusFx fx = new ColossusFx(FxTypes.FX, level);
		fx.setPos(at.x, at.y, at.z);
		fx.setYRot(yaw);
		fx.yRotO = yaw;
		fx.entityData.set(KIND, (byte) kind.ordinal());
		fx.entityData.set(SIZE, size);
		fx.entityData.set(LIFE, life);
		return fx;
	}

	public ColossusFx length(float length) {
		this.entityData.set(LENGTH, length);
		return this;
	}

	/** Fill time of runes and lines; growth time of the orb; contraction time of the vortex. */
	public ColossusFx timer(int ticks) {
		this.entityData.set(TIMER, Math.max(1, ticks));
		return this;
	}

	public ColossusFx tilt(float degrees) {
		this.entityData.set(TILT, degrees);
		return this;
	}

	public ColossusFx color(int argb) {
		this.entityData.set(COLOR, argb);
		return this;
	}

	/** Follows another entity: {@code up} blocks above it and {@code forward} blocks in front of its body. */
	public ColossusFx anchor(Entity to, float up, float forward) {
		this.entityData.set(ANCHOR, to.getId());
		this.entityData.set(ANCHOR_OFFSET, new Vector3f(0, up, forward));
		this.followAnchor();
		return this;
	}

	public ColossusFx motion(Vec3 perTick, float gravity) {
		this.entityData.set(MOTION, new Vector3f((float) perTick.x, (float) perTick.y, (float) perTick.z));
		this.entityData.set(GRAVITY, gravity);
		return this;
	}

	public ColossusFx spawn() {
		this.level().addFreshEntity(this);
		return this;
	}

	// ------------------------------------------------------------------ data
	@Override
	protected void defineSynchedData(SynchedEntityData.Builder builder) {
		builder.define(KIND, (byte) 0);
		builder.define(SIZE, 1f);
		builder.define(LENGTH, 1f);
		builder.define(TIMER, 20);
		builder.define(LIFE, 40);
		builder.define(TILT, 0f);
		builder.define(COLOR, PALE);
		builder.define(ANCHOR, -1);
		builder.define(ANCHOR_OFFSET, new Vector3f());
		builder.define(MOTION, new Vector3f());
		builder.define(GRAVITY, 0f);
	}

	public Kind kind() {
		return Kind.values()[Mth.clamp(this.entityData.get(KIND), 0, Kind.values().length - 1)];
	}

	public float size() {
		return this.entityData.get(SIZE);
	}

	public float lengthValue() {
		return this.entityData.get(LENGTH);
	}

	public int timerTicks() {
		return this.entityData.get(TIMER);
	}

	public int life() {
		return this.entityData.get(LIFE);
	}

	public float tiltDegrees() {
		return this.entityData.get(TILT);
	}

	public int colorValue() {
		return this.entityData.get(COLOR);
	}

	/** Ticks since this effect appeared on this side. */
	public int age() {
		return this.age;
	}

	// ------------------------------------------------------------------ ticking
	private void followAnchor() {
		int id = this.entityData.get(ANCHOR);
		if (id < 0) return;
		Entity to = this.level().getEntity(id);
		if (to == null) return;
		Vector3fc off = this.entityData.get(ANCHOR_OFFSET);
		float yaw = to instanceof LivingEntity living ? living.yBodyRot : to.getYRot();
		float r = yaw * Mth.DEG_TO_RAD;
		this.setPos(to.getX() - Mth.sin(r) * off.z(), to.getY() + off.y(), to.getZ() + Mth.cos(r) * off.z());
		this.setYRot(yaw);
	}

	@Override
	public void tick() {
		this.age++;
		if (this.entityData.get(ANCHOR) >= 0) {
			this.followAnchor();
		} else {
			if (this.motion == null) {
				Vector3fc m = this.entityData.get(MOTION);
				this.motion = new Vec3(m.x(), m.y(), m.z());
			}
			if (this.motion.lengthSqr() > 0) {
				this.setPos(this.getX() + this.motion.x, this.getY() + this.motion.y, this.getZ() + this.motion.z);
				this.motion = this.motion.add(0, -this.entityData.get(GRAVITY), 0);
			}
		}
		if (!this.level().isClientSide() && this.age > this.life() + 4) this.discard();
	}

	@Override
	public boolean shouldRenderAtSqrDistance(double distance) {
		return distance < 160 * 160;
	}

	@Override
	public boolean isPickable() {
		return false;
	}

	@Override
	public boolean isAttackable() {
		return false;
	}

	@Override
	public boolean canBeCollidedWith(Entity other) {
		return false;
	}

	@Override
	public boolean hurtServer(ServerLevel level, DamageSource source, float amount) {
		return false;
	}

	@Override
	public boolean shouldBeSaved() {
		return false;
	}

	@Override
	protected void readAdditionalSaveData(ValueInput input) {
	}

	@Override
	protected void addAdditionalSaveData(ValueOutput output) {
	}

	// ------------------------------------------------------------------ GeckoLib
	private static final RawAnimation ERUPT = RawAnimation.begin().thenPlayAndHold("fx.erupt");
	private static final RawAnimation SHATTER = RawAnimation.begin().thenPlayAndHold("fx.shatter");
	private static final RawAnimation SPIN = RawAnimation.begin().thenLoop("fx.spin");
	private static final RawAnimation VORTEX_SPIN = RawAnimation.begin().thenLoop("fx.vortex");
	private static final RawAnimation ORB = RawAnimation.begin().thenLoop("fx.orb");
	private static final RawAnimation APPEAR = RawAnimation.begin().thenPlayAndHold("fx.appear");
	private static final RawAnimation DISC_SPIN = RawAnimation.begin().thenLoop("fx.disc_spin");
	private static final RawAnimation FILL = RawAnimation.begin().thenPlayAndHold("fx.fill");
	private static final RawAnimation FILL_LINE = RawAnimation.begin().thenPlayAndHold("fx.fill_line");

	@Override
	public void registerControllers(AnimatableManager.ControllerRegistrar controllers) {
		controllers.add(new AnimationController<ColossusFx>("main", 0, test -> switch (this.kind()) {
			case SPIKE -> test.setAndContinue(this.age >= this.life() - SHATTER_TICKS ? SHATTER : ERUPT);
			case METEOR, CHUNK -> test.setAndContinue(SPIN);
			case VORTEX -> test.setAndContinue(VORTEX_SPIN);
			case ORB -> test.setAndContinue(ORB);
			case RUNE, LINE -> test.setAndContinue(APPEAR);
			case RING -> PlayState.STOP;
		}), new AnimationController<ColossusFx>("fill", 0, test -> {
			Kind kind = this.kind();
			if (kind != Kind.RUNE && kind != Kind.LINE) return PlayState.STOP;
			test.setControllerSpeed(20f / this.timerTicks());     // the fill animation is one second long
			return test.setAndContinue(kind == Kind.RUNE ? FILL : FILL_LINE);
		}), new AnimationController<ColossusFx>("spin", 0, test -> this.kind() == Kind.RUNE ? test.setAndContinue(DISC_SPIN) : PlayState.STOP));
	}

	@Override
	public AnimatableInstanceCache getAnimatableInstanceCache() {
		return this.cache;
	}
}
