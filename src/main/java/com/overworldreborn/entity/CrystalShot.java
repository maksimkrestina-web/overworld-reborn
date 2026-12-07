package com.overworldreborn.entity;

import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.monster.Monster;
import net.minecraft.world.entity.projectile.throwableitemprojectile.Snowball;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.EntityHitResult;
import net.minecraft.world.phys.HitResult;

/** A crystal bullet: rendered by the client as a flying amethyst shard (vanilla thrown-item renderer). */
public class CrystalShot extends Snowball {
	private final float damage;

	public CrystalShot(Level level, LivingEntity owner, float damage) {
		super(level, owner, new ItemStack(Items.AMETHYST_SHARD));
		this.damage = damage;
		this.setNoGravity(true);
	}

	@Override
	protected void onHitEntity(EntityHitResult result) {
		if (result.getEntity() instanceof Monster) return;
		if (this.level() instanceof ServerLevel level) {
			result.getEntity().hurtServer(level, this.damageSources().thrown(this, this.getOwner()), this.damage);
		}
	}

	@Override
	protected void onHit(HitResult result) {
		if (this.level() instanceof ServerLevel level) {
			Abilities.fx(level, Abilities.dust(0xC88BFF, 1.4f), this.getX(), this.getY(), this.getZ(), 8, 0.15, 0.15, 0.15, 0.05);
			level.playSound(null, this.getX(), this.getY(), this.getZ(), SoundEvents.AMETHYST_CLUSTER_BREAK, SoundSource.HOSTILE, 1.0f, 1.3f);
		}
		super.onHit(result);
	}

	@Override
	public void tick() {
		super.tick();
		if (this.level() instanceof ServerLevel level) {
			if (this.tickCount > 80) this.discard();
			Abilities.fx(level, ParticleTypes.END_ROD, this.getX(), this.getY(), this.getZ(), 1, 0, 0, 0, 0);
		}
	}
}
