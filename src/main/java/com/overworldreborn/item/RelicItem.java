package com.overworldreborn.item;

import java.util.List;

import net.minecraft.core.particles.DustParticleOptions;
import net.minecraft.core.particles.ParticleOptions;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.monster.Enemy;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.entity.projectile.hurtingprojectile.SmallFireball;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.Vec3;

/** An item with an active power used with right click (with a cooldown). */
public class RelicItem extends Item {
	public enum Power {
		STARFALL, COLOSSUS_HEART, TREANT_SEED, TYRANT_CORE, YETI_FANG, QUEEN_STINGER, BOG_EYE, PUMPKIN_LANTERN, WIND_DASH, KINGS_DECREE
	}

	private final Power power;
	private final int cooldown;

	public RelicItem(Properties properties, Power power, int cooldownTicks) {
		super(properties);
		this.power = power;
		this.cooldown = cooldownTicks;
	}

	private static void sound(ServerLevel level, Player p, SoundEvent s, float pitch) {
		level.playSound(null, p.getX(), p.getY(), p.getZ(), s, SoundSource.PLAYERS, 1.0f, pitch);
	}

	private static List<LivingEntity> enemies(ServerLevel level, Player p, Vec3 c, double r) {
		return level.getEntitiesOfClass(LivingEntity.class, p.getBoundingBox().move(c.subtract(p.position())).inflate(r),
				e -> e != p && e.isAlive() && e instanceof Enemy && e.distanceToSqr(c) <= r * r);
	}

	private static void burst(ServerLevel level, Vec3 c, ParticleOptions particle, int n, double spread) {
		level.sendParticles(particle, c.x, c.y + 1, c.z, n, spread, spread * 0.6, spread, 0.05);
	}

	@Override
	public InteractionResult use(Level level, Player player, InteractionHand hand) {
		ItemStack stack = player.getItemInHand(hand);
		if (level instanceof ServerLevel server) {
			if (!this.activate(server, player)) {
				return InteractionResult.FAIL;
			}
			player.getCooldowns().addCooldown(stack, this.cooldown);
		}
		return InteractionResult.SUCCESS;
	}

	private boolean activate(ServerLevel level, Player p) {
		Vec3 look = p.getLookAngle();
		switch (this.power) {
			case STARFALL -> {
				Vec3 target = p.pick(32, 0, false).getLocation();
				for (int i = 0; i < 6; i++) {
					SmallFireball fb = new SmallFireball(level, p, new Vec3(p.getRandom().triangle(0, 0.15), -1, p.getRandom().triangle(0, 0.15)));
					fb.setPos(target.x + p.getRandom().triangle(0, 3), target.y + 14 + i * 1.5, target.z + p.getRandom().triangle(0, 3));
					level.addFreshEntity(fb);
				}
				burst(level, target, ParticleTypes.END_ROD, 40, 1.5);
				sound(level, p, SoundEvents.FIREWORK_ROCKET_LAUNCH, 0.6f);
			}
			case COLOSSUS_HEART -> {
				p.addEffect(new MobEffectInstance(MobEffects.RESISTANCE, 200, 1));
				p.addEffect(new MobEffectInstance(MobEffects.ABSORPTION, 200, 1));
				burst(level, p.position(), new DustParticleOptions(0xB37BFF, 1.5f), 40, 0.8);
				sound(level, p, SoundEvents.AMETHYST_BLOCK_RESONATE, 0.8f);
			}
			case TREANT_SEED -> {
				p.addEffect(new MobEffectInstance(MobEffects.REGENERATION, 200, 1));
				p.heal(6);
				p.removeEffect(MobEffects.POISON);
				burst(level, p.position(), ParticleTypes.HAPPY_VILLAGER, 30, 0.8);
				sound(level, p, SoundEvents.BIG_DRIPLEAF_TILT_UP, 1.0f);
			}
			case TYRANT_CORE -> {
				for (int i = -1; i <= 1; i++) {
					Vec3 dir = look.yRot(i * 0.15f);
					SmallFireball fb = new SmallFireball(level, p, dir);
					fb.setPos(p.getX() + dir.x, p.getEyeY() - 0.1, p.getZ() + dir.z);
					level.addFreshEntity(fb);
				}
				sound(level, p, SoundEvents.BLAZE_SHOOT, 1.0f);
			}
			case YETI_FANG -> {
				for (LivingEntity e : enemies(level, p, p.position(), 8)) {
					e.addEffect(new MobEffectInstance(MobEffects.SLOWNESS, 100, 3), p);
					e.hurtServer(level, p.damageSources().playerAttack(p), 4);
				}
				burst(level, p.position(), ParticleTypes.SNOWFLAKE, 120, 4);
				sound(level, p, SoundEvents.POWDER_SNOW_BREAK, 0.6f);
			}
			case QUEEN_STINGER -> {
				p.setDeltaMovement(look.x * 1.8, 0.3, look.z * 1.8);
				p.hurtMarked = true;
				Vec3 land = p.position().add(look.scale(5));
				for (LivingEntity e : enemies(level, p, land, 4)) {
					e.addEffect(new MobEffectInstance(MobEffects.POISON, 120, 1), p);
				}
				burst(level, land, new DustParticleOptions(0xE0B060, 1.4f), 30, 1.5);
				sound(level, p, SoundEvents.PLAYER_ATTACK_SWEEP, 1.2f);
			}
			case BOG_EYE -> {
				p.addEffect(new MobEffectInstance(MobEffects.NIGHT_VISION, 1200, 0));
				p.addEffect(new MobEffectInstance(MobEffects.WATER_BREATHING, 1200, 0));
				p.addEffect(new MobEffectInstance(MobEffects.INVISIBILITY, 300, 0));
				burst(level, p.position(), ParticleTypes.SNEEZE, 30, 0.8);
				sound(level, p, SoundEvents.SLIME_SQUISH, 0.7f);
			}
			case PUMPKIN_LANTERN -> {
				for (LivingEntity e : enemies(level, p, p.position(), 10)) {
					e.addEffect(new MobEffectInstance(MobEffects.WEAKNESS, 120, 1), p);
					e.addEffect(new MobEffectInstance(MobEffects.SLOWNESS, 120, 1), p);
					e.addEffect(new MobEffectInstance(MobEffects.GLOWING, 200, 0), p);
				}
				burst(level, p.position(), ParticleTypes.FLAME, 80, 3);
				sound(level, p, SoundEvents.WITCH_CELEBRATE, 0.8f);
			}
			case WIND_DASH -> {
				Vec3 start = p.position();
				p.setDeltaMovement(look.x * 2.2, 0.15, look.z * 2.2);
				p.hurtMarked = true;
				for (int i = 1; i <= 8; i++) {
					Vec3 pt = start.add(look.scale(i));
					level.sendParticles(ParticleTypes.SWEEP_ATTACK, pt.x, pt.y + 1, pt.z, 1, 0, 0, 0, 0);
					for (LivingEntity e : enemies(level, p, pt, 1.5)) {
						e.hurtServer(level, p.damageSources().playerAttack(p), 7);
					}
				}
				sound(level, p, SoundEvents.PLAYER_ATTACK_SWEEP, 0.8f);
			}
			case KINGS_DECREE -> {
				p.addEffect(new MobEffectInstance(MobEffects.STRENGTH, 600, 0));
				p.addEffect(new MobEffectInstance(MobEffects.RESISTANCE, 600, 0));
				burst(level, p.position(), new DustParticleOptions(0xFFCC33, 1.6f), 40, 0.8);
				sound(level, p, SoundEvents.ILLUSIONER_CAST_SPELL, 1.0f);
			}
		}
		return true;
	}
}
