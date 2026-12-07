package com.overworldreborn.entity;

import net.minecraft.ChatFormatting;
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

	@Override
	protected void customServerAiStep(ServerLevel level) {
		super.customServerAiStep(level);
		this.bossEvent.setProgress(this.getHealth() / this.getMaxHealth());
		if (!this.enraged && this.getHealth() < this.getMaxHealth() * 0.5f) {
			this.enraged = true;
			this.bossEvent.setColor(BossEvent.BossBarColor.RED);
			level.sendParticles(ParticleTypes.ANGRY_VILLAGER, this.getX(), this.getY() + this.getBbHeight(), this.getZ(), 20, 1.0, 0.5, 1.0, 0.1);
			Abilities.sound(level, this, SoundEvents.RAVAGER_ROAR, 3.0f, 0.5f);
			Abilities.announce(level, this, Component.translatable("boss.overworld_reborn.enraged", this.getDisplayName()).withStyle(ChatFormatting.RED));
			this.onEnrage(level);
		}
	}

	@Override
	public void startSeenByPlayer(ServerPlayer player) {
		super.startSeenByPlayer(player);
		this.bossEvent.addPlayer(player);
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
