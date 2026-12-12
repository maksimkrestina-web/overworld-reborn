package com.overworldreborn.entity;

import net.minecraft.ChatFormatting;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.network.protocol.game.ClientboundSetSubtitleTextPacket;
import net.minecraft.network.protocol.game.ClientboundSetTitleTextPacket;
import net.minecraft.network.protocol.game.ClientboundSetTitlesAnimationPacket;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.entity.player.Player;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerBossEvent;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.world.BossEvent;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.monster.Monster;
import net.minecraft.world.level.Level;

/** A biome boss: boss bar, second phase below half health, never despawns. */
public abstract class RebornBoss extends RebornMonster {
	private final ServerBossEvent bossEvent;
	private boolean enraged;

	protected RebornBoss(EntityType<? extends Monster> type, Level level, BossEvent.BossBarColor color) {
		super(type, level);
		this.bossEvent = new ServerBossEvent(this.getDisplayName(), color, BossEvent.BossBarOverlay.NOTCHED_10);
		this.bossEvent.setDarkenScreen(false);
		this.setPersistenceRequired();
		this.xpReward = 150;
	}

	@Override
	protected boolean isEnragedState() {
		return this.enraged;
	}

	/** Called once when health drops below 50%. */
	protected void onEnrage(ServerLevel level) {
		this.addEffect(new MobEffectInstance(MobEffects.SPEED, 20 * 600, 0));
		this.addEffect(new MobEffectInstance(MobEffects.STRENGTH, 20 * 600, 0));
	}

	private boolean introduced;
	private int staggerTicks;
	private int invulnerableTicks;
	private float recentDamage;
	private int recentTimer;

	@Override
	protected boolean canUseAbilities() {
		return this.staggerTicks <= 0 && this.invulnerableTicks <= 0;
	}

	/** Big hits in a short window break the boss's guard: it staggers and takes extra damage. */
	@Override
	public boolean hurtServer(ServerLevel level, DamageSource source, float amount) {
		if (this.invulnerableTicks > 0) {
			return false;
		}
		if (this.staggerTicks > 0) {
			amount *= 1.35f;
		}
		boolean hurt = super.hurtServer(level, source, amount);
		if (hurt && this.staggerTicks <= 0 && source.getEntity() instanceof Player) {
			this.recentDamage += amount;
			this.recentTimer = 80;
			if (this.recentDamage > this.getMaxHealth() * 0.1f) {
				this.recentDamage = 0;
				this.staggerTicks = 60;
				this.onStagger(level);
				this.pendingAbility = -1;
				this.addEffect(new MobEffectInstance(MobEffects.SLOWNESS, 60, 6));
				Abilities.sound(level, this, SoundEvents.ANVIL_LAND, 1.2f, 0.6f);
			}
		}
		return hurt;
	}

	/** Called when the boss loses its balance (big damage burst). */
	protected void onStagger(ServerLevel level) {
	}

	protected void setInvulnerableFor(int ticks) {
		this.invulnerableTicks = Math.max(this.invulnerableTicks, ticks);
	}

	protected void setBarColor(BossEvent.BossBarColor color) {
		this.bossEvent.setColor(color);
	}

	protected boolean isStaggered() {
		return this.staggerTicks > 0;
	}

	/** Knocks the boss off balance outright (it rammed something): same as a guard break. */
	protected void stun(ServerLevel level, int ticks) {
		if (this.staggerTicks >= ticks) return;
		this.staggerTicks = ticks;
		this.recentDamage = 0;
		this.pendingAbility = -1;
		this.onStagger(level);
		Abilities.sound(level, this, SoundEvents.ANVIL_LAND, 1.2f, 0.6f);
	}

	/** For bosses that save their fight: the phase change already happened before the world was closed. */
	protected void restoreEnraged(BossEvent.BossBarColor color) {
		this.enraged = true;
		this.bossEvent.setColor(color);
	}

	private void introduce(ServerLevel level) {
		this.introduced = true;
		String path = BuiltInRegistries.ENTITY_TYPE.getKey(this.getType()).getPath();
		for (ServerPlayer p : level.getEntitiesOfClass(ServerPlayer.class, this.getBoundingBox().inflate(40))) {
			p.connection.send(new ClientboundSetTitlesAnimationPacket(10, 60, 20));
			p.connection.send(new ClientboundSetTitleTextPacket(this.getDisplayName().copy().withStyle(ChatFormatting.GOLD, ChatFormatting.BOLD)));
			p.connection.send(new ClientboundSetSubtitleTextPacket(Component.translatable("boss.overworld_reborn." + path + ".title").withStyle(ChatFormatting.GRAY)));
		}
		Abilities.sound(level, this, SoundEvents.ENDER_DRAGON_GROWL, 2.5f, 0.7f);
	}

	/** Illusions and other boss copies: no title, no boss bar, no phase change. */
	protected boolean isMinion() {
		return false;
	}

	/** Phase-change threshold (fraction of max health). */
	protected float enrageAt() {
		return 0.5f;
	}

	@Override
	protected void customServerAiStep(ServerLevel level) {
		if (this.isMinion()) {
			super.customServerAiStep(level);
			return;
		}
		if (!this.introduced && this.getTarget() instanceof ServerPlayer) {
			this.introduce(level);
		}
		if (this.invulnerableTicks > 0) {
			this.invulnerableTicks--;
		}
		if (this.recentTimer > 0 && --this.recentTimer == 0) {
			this.recentDamage = 0;
		}
		if (this.staggerTicks > 0) {
			this.staggerTicks--;
			if (this.staggerTicks % 5 == 0) {
				for (int k = 0; k < 6; k++) {
					double a = k * Math.PI / 3 + this.tickCount * 0.2;
					level.sendParticles(Abilities.dust(0xFFE040, 1.2f), this.getX() + Math.cos(a) * 1.2, this.getY() + this.getBbHeight() + 0.3,
							this.getZ() + Math.sin(a) * 1.2, 1, 0, 0, 0, 0);
				}
			}
		}
		super.customServerAiStep(level);
		this.bossEvent.setProgress(this.getHealth() / this.getMaxHealth());
		if (!this.enraged && this.getHealth() < this.getMaxHealth() * this.enrageAt()) {
			this.enraged = true;
			this.bossEvent.setColor(BossEvent.BossBarColor.RED);
			level.sendParticles(ParticleTypes.ANGRY_VILLAGER, this.getX(), this.getY() + this.getBbHeight(), this.getZ(), 20, 1.0, 0.5, 1.0, 0.1);
			Abilities.sound(level, this, SoundEvents.RAVAGER_ROAR, 3.0f, 0.5f);
			Abilities.announce(level, this, Component.translatable("boss.overworld_reborn.enraged", this.getDisplayName()).withStyle(ChatFormatting.RED));
			this.onEnrage(level);
			this.invulnerableTicks = 40;               // phase change: brief invulnerability + shockwave
			this.staggerTicks = 0;
			level.sendParticles(ParticleTypes.EXPLOSION, this.getX(), this.getY() + 1, this.getZ(), 6, 2.0, 0.5, 2.0, 0);
			Abilities.hurtArea(this, level, this.position(), 7.0, 3.0f, 1.6, null, 0, 0);
		}
	}

	@Override
	public void startSeenByPlayer(ServerPlayer player) {
		super.startSeenByPlayer(player);
		if (!this.isMinion()) this.bossEvent.addPlayer(player);
	}

	@Override
	public void stopSeenByPlayer(ServerPlayer player) {
		super.stopSeenByPlayer(player);
		this.bossEvent.removePlayer(player);
	}

	@Override
	public boolean removeWhenFarAway(double distance) {
		return false;
	}

	@Override
	protected double chaseSpeed() {
		return 1.0;
	}

	@Override
	protected int windupTicks() {
		return 20;
	}

	@Override
	public float abilityDamageScale() {
		return 0.55f;
	}
}
