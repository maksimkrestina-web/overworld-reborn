package com.overworldreborn.entity;

import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.LivingEntity;

/**
 * A special attack used by a {@link RebornMonster}. Abilities fire automatically when their
 * cooldown has passed and the current target is within range.
 */
public final class Ability {
	@FunctionalInterface
	public interface Action {
		/** @return true if the ability was actually used (starts the cooldown). */
		boolean use(RebornMonster self, LivingEntity target, ServerLevel level);
	}

	final Action action;
	final int cooldown;
	final double minRange;
	final double maxRange;
	int initialDelay = 40;
	float chance = 1.0f;
	boolean needsSight = true;
	boolean enragedOnly = false;
	int animation = RebornMonster.ACTION_CAST;

	private Ability(Action action, int cooldown, double minRange, double maxRange) {
		this.action = action;
		this.cooldown = cooldown;
		this.minRange = minRange;
		this.maxRange = Math.min(maxRange, 14.0);
	}

	public static Ability of(int cooldown, double minRange, double maxRange, Action action) {
		return new Ability(action, cooldown, minRange, maxRange);
	}

	public Ability delay(int ticks) {
		this.initialDelay = ticks;
		return this;
	}

	public Ability chance(float chance) {
		this.chance = chance;
		return this;
	}

	public Ability noSight() {
		this.needsSight = false;
		return this;
	}

	public Ability enragedOnly() {
		this.enragedOnly = true;
		return this;
	}

	public Ability anim(int animation) {
		this.animation = animation;
		return this;
	}
}
