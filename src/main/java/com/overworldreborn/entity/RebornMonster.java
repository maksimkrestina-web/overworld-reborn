package com.overworldreborn.entity;

import net.minecraft.sounds.SoundEvents;

import net.minecraft.core.particles.ParticleTypes;

import software.bernie.geckolib.animatable.GeoEntity;
import software.bernie.geckolib.animatable.instance.AnimatableInstanceCache;
import software.bernie.geckolib.animatable.manager.AnimatableManager;
import software.bernie.geckolib.util.GeckoLibUtil;
import java.util.ArrayList;
import java.util.List;

import net.minecraft.network.syncher.EntityDataAccessor;
import net.minecraft.network.syncher.EntityDataSerializers;
import net.minecraft.network.syncher.SynchedEntityData;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.goal.FloatGoal;
import net.minecraft.world.entity.ai.goal.LookAtPlayerGoal;
import net.minecraft.world.entity.ai.goal.MeleeAttackGoal;
import net.minecraft.world.entity.ai.goal.RandomLookAroundGoal;
import net.minecraft.world.entity.ai.goal.WaterAvoidingRandomStrollGoal;
import net.minecraft.world.entity.ai.goal.target.HurtByTargetGoal;
import net.minecraft.world.entity.ai.goal.target.NearestAttackableTargetGoal;
import net.minecraft.world.entity.monster.Monster;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.Level;

/**
 * Base class for every hostile creature of the mod. Subclasses describe their special
 * attacks as a list of {@link Ability abilities}; melee hits can add extra effects.
 */
public abstract class RebornMonster extends Monster implements GeoEntity {
	private final AnimatableInstanceCache geoCache = GeckoLibUtil.createInstanceCache(this);

	@Override
	protected void tickDeath() {
		MobAnims.tickDeath(this);
	}

	@Override
	public void registerControllers(AnimatableManager.ControllerRegistrar controllers) {
		MobAnims.register(this, controllers);
	}

	@Override
	public AnimatableInstanceCache getAnimatableInstanceCache() {
		return this.geoCache;
	}

	@Override
	public boolean hurtServer(net.minecraft.server.level.ServerLevel level, net.minecraft.world.damagesource.DamageSource source, float amount) {
		boolean hurt = super.hurtServer(level, source, amount);
		if (hurt && !this.isDeadOrDying()) this.triggerAnim("hurt", "hurt");
		return hurt;
	}

	public static final int ACTION_NONE = 0;
	public static final int ACTION_CAST = 1;
	public static final int ACTION_SLAM = 2;
	public static final int ACTION_LEAP = 3;
	public static final int ACTION_ROAR = 4;

	private static final EntityDataAccessor<Byte> ACTION = SynchedEntityData.defineId(RebornMonster.class, EntityDataSerializers.BYTE);

	private final List<Ability> abilities = new ArrayList<>();
	private final int[] cooldowns;
	private int actionTicks;

	protected RebornMonster(EntityType<? extends Monster> type, Level level) {
		super(type, level);
		addAbilities(this.abilities);
		this.cooldowns = new int[this.abilities.size()];
		for (int i = 0; i < this.cooldowns.length; i++) {
			this.cooldowns[i] = this.abilities.get(i).initialDelay;
		}
	}

	/** Called once from the constructor: register special attacks here. */
	protected abstract void addAbilities(List<Ability> list);

	/** Extra effects applied when a melee hit lands. */
	protected void onMeleeHit(ServerLevel level, LivingEntity target) {
	}

	protected double chaseSpeed() {
		return 1.15;
	}

	protected boolean isEnragedState() {
		return false;
	}

	@Override
	protected void defineSynchedData(SynchedEntityData.Builder builder) {
		super.defineSynchedData(builder);
		builder.define(ACTION, (byte) 0);
	}

	public int getAction() {
		return this.entityData.get(ACTION);
	}

	public void setAction(int action, int ticks) {
		this.entityData.set(ACTION, (byte) action);
		this.actionTicks = ticks;
		switch (action) {
			case ACTION_CAST -> this.triggerAnim("action", "cast");
			case ACTION_SLAM -> this.triggerAnim("action", "slam");
			case ACTION_LEAP -> this.triggerAnim("action", "leap");
			case ACTION_ROAR -> this.triggerAnim("action", "roar");
			default -> {
			}
		}
	}

	@Override
	protected void registerGoals() {
		this.goalSelector.addGoal(0, new FloatGoal(this));
		this.goalSelector.addGoal(2, new MeleeAttackGoal(this, this.chaseSpeed(), true));
		this.goalSelector.addGoal(5, new WaterAvoidingRandomStrollGoal(this, 0.8));
		this.goalSelector.addGoal(6, new LookAtPlayerGoal(this, Player.class, 12.0F));
		this.goalSelector.addGoal(7, new RandomLookAroundGoal(this));
		this.targetSelector.addGoal(1, new HurtByTargetGoal(this));
		this.targetSelector.addGoal(2, new NearestAttackableTargetGoal<>(this, Player.class, true));
	}

	@Override
	protected void customServerAiStep(ServerLevel level) {
		super.customServerAiStep(level);
		if (this.actionTicks > 0 && --this.actionTicks == 0) {
			this.entityData.set(ACTION, (byte) 0);
		}
		int speed = this.isEnragedState() ? 2 : 1;
		LivingEntity target = this.getTarget();
		boolean used = false;
		for (int i = 0; i < this.abilities.size(); i++) {
			if (this.cooldowns[i] > 0) {
				this.cooldowns[i] = Math.max(0, this.cooldowns[i] - speed);
				continue;
			}
			if (used || this.pendingAbility >= 0 || !this.canUseAbilities() || target == null || !target.isAlive()) {
				continue;
			}
			Ability ability = this.abilities.get(i);
			if (!this.allowAbility(i)) {
				continue;
			}
			if (ability.enragedOnly && !this.isEnragedState()) {
				continue;
			}
			double distance = this.distanceTo(target);
			if (distance < ability.minRange || distance > ability.maxRange) {
				continue;
			}
			if (ability.needsSight && !this.hasLineOfSight(target)) {
				continue;
			}
			if (this.getRandom().nextFloat() > ability.chance) {
				this.cooldowns[i] = 20;
				continue;
			}
			// telegraph: wind up first, strike later (gives the player time to react)
			this.cooldowns[i] = (int) (ability.cooldown * 1.3f);
			this.pendingAbility = i;
			this.pendingTicks = this.windupTicks();
			this.pendingX = target.getX();
			this.pendingY = target.getY();
			this.pendingZ = target.getZ();
			this.setAction(ability.animation, this.pendingTicks + 12);
			this.telegraphStart(level);
			used = true;
		}
		if (this.pendingAbility >= 0 && this.pendingTicks % 4 == 0) {
			for (int k = 0; k < 16; k++) {        // red warning ring where the blow will land
				double a = k * Math.PI / 8;
				Abilities.fx(level, this.telegraphParticle(), this.pendingX + Math.cos(a) * 2.5, this.pendingY + 0.15,
						this.pendingZ + Math.sin(a) * 2.5, 1, 0, 0, 0, 0);
			}
		}
		if (this.pendingAbility >= 0 && --this.pendingTicks <= 0) {
			Ability ability = this.abilities.get(this.pendingAbility);
			this.pendingAbility = -1;
			if (target != null && target.isAlive() && this.distanceTo(target) <= ability.maxRange + 3) {
				ability.action.use(this, target, level);
			}
		}
	}

	/** Lets subclasses switch abilities off per individual (e.g. illusions). */
	protected boolean allowAbility(int index) {
		return true;
	}

	/** Wind-up cue: what the player sees and hears before a special attack. */
	protected void telegraphStart(ServerLevel level) {
		level.sendParticles(ParticleTypes.CRIT, this.getX(), this.getY() + this.getBbHeight() + 0.4, this.getZ(), 12, 0.3, 0.2, 0.3, 0.05);
		this.playSound(SoundEvents.EVOKER_PREPARE_ATTACK, 0.8f, 1.3f);
	}

	protected net.minecraft.core.particles.ParticleOptions telegraphParticle() {
		return Abilities.dust(0xFF3030, 1.6f);
	}

	protected int pendingAbility = -1;
	protected double pendingX, pendingY, pendingZ;

	protected boolean canUseAbilities() {
		return true;
	}
	protected int pendingTicks;

	/** Ticks between the warning and the hit. */
	protected int windupTicks() {
		return 12;
	}

	/** Multiplier for all area/ability damage of this creature. */
	public float abilityDamageScale() {
		return 0.75f;
	}

	@Override
	public boolean doHurtTarget(ServerLevel level, Entity target) {
		boolean hit = super.doHurtTarget(level, target);
		if (hit) this.triggerAnim("action", "attack");
		if (hit && target instanceof LivingEntity living) {
			this.onMeleeHit(level, living);
		}
		return hit;
	}
}
