package com.overworldreborn.entity;

import static com.overworldreborn.entity.Abilities.*;

import java.util.List;

import com.overworldreborn.registry.ModEntities;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.world.BossEvent;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.attributes.AttributeSupplier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.monster.Monster;
import net.minecraft.world.level.Level;

/** All hostile creatures and bosses of the mod. */
public final class ModMobs {
	private ModMobs() {
	}

	static AttributeSupplier.Builder stats(double health, double damage, double speed, double armor, double knockRes, double follow) {
		return Monster.createMonsterAttributes()
				.add(Attributes.MAX_HEALTH, health)
				.add(Attributes.ATTACK_DAMAGE, damage)
				.add(Attributes.MOVEMENT_SPEED, speed)
				.add(Attributes.ARMOR, armor)
				.add(Attributes.KNOCKBACK_RESISTANCE, knockRes)
				.add(Attributes.FOLLOW_RANGE, follow);
	}

	static final int AMETHYST = 0xB37BFF;
	static final int LEAF = 0x4F9A3A;
	static final int LAVA = 0xFF6A1A;
	static final int ICE = 0x9FE0FF;
	static final int SAND = 0xE0B060;
	static final int BOG = 0x5A8A3A;
	static final int PUMPKIN = 0xFF8A1A;
	static final int JADE = 0x2FD08A;

	// ================================================================ regular mobs

	/** Crystal Wastes: a quartz-backed crawler that leaps and bursts shards around its prey. */
	public static class CrystalCrawler extends RebornMonster {
		public CrystalCrawler(EntityType<? extends Monster> type, Level level) { super(type, level); }

		public static AttributeSupplier.Builder createAttributes() { return stats(22, 4, 0.3, 6, 0.2, 24); }

		@Override
		protected void addAbilities(List<Ability> a) {
			a.add(Ability.of(70, 3, 10, leap(0.7)).anim(ACTION_LEAP));
			a.add(Ability.of(120, 0, 5, shardRing(6, 2.5, 4, dust(AMETHYST, 1.4f), null)).delay(60));
		}

		@Override
		protected void onMeleeHit(ServerLevel level, LivingEntity target) {
			target.addEffect(new MobEffectInstance(MobEffects.SLOWNESS, 40, 0), this);
		}
	}

	/** Great Forest: small, fast goblins that hunt in packs. */
	public static class ForestGoblin extends RebornMonster {
		public ForestGoblin(EntityType<? extends Monster> type, Level level) { super(type, level); }

		public static AttributeSupplier.Builder createAttributes() { return stats(16, 3, 0.34, 2, 0, 24); }

		@Override
		protected void addAbilities(List<Ability> a) {
			a.add(Ability.of(60, 3, 8, leap(0.8)).anim(ACTION_LEAP));
		}

		@Override
		protected void onMeleeHit(ServerLevel level, LivingEntity target) {
			if (this.getRandom().nextFloat() < 0.3f) target.addEffect(new MobEffectInstance(MobEffects.WEAKNESS, 60, 0), this);
		}

		@Override
		protected double chaseSpeed() { return 1.3; }
	}

	/** Volcanic Crags: spits fire and sets its prey ablaze. */
	public static class MagmaSalamander extends RebornMonster {
		public MagmaSalamander(EntityType<? extends Monster> type, Level level) { super(type, level); }

		public static AttributeSupplier.Builder createAttributes() { return stats(26, 5, 0.27, 4, 0.2, 24); }

		@Override
		protected void addAbilities(List<Ability> a) {
			a.add(Ability.of(50, 4, 16, fireballs(1)));
			a.add(Ability.of(90, 0, 5, breath(5, 4, ParticleTypes.FLAME, true, null)).delay(80));
		}

		@Override
		protected void onMeleeHit(ServerLevel level, LivingEntity target) {
			target.igniteForSeconds(3);
		}
	}

	/** Frost Fangs: a huge troll that slams the ground and throws frost. */
	public static class SnowTroll extends RebornMonster {
		public SnowTroll(EntityType<? extends Monster> type, Level level) { super(type, level); }

		public static AttributeSupplier.Builder createAttributes() { return stats(44, 8, 0.23, 6, 0.6, 24); }

		@Override
		protected void addAbilities(List<Ability> a) {
			a.add(Ability.of(90, 0, 4, slam(3.5, 6, 0.8, ParticleTypes.SNOWFLAKE, MobEffects.SLOWNESS)).anim(ACTION_SLAM));
			a.add(Ability.of(70, 4, 14, beam(4, ParticleTypes.SNOWFLAKE, MobEffects.SLOWNESS, 60, 1, SoundEvents.POWDER_SNOW_BREAK)));
		}
	}

	/** Desert Oasis: poisonous scorpion. */
	public static class DesertScorpion extends RebornMonster {
		public DesertScorpion(EntityType<? extends Monster> type, Level level) { super(type, level); }

		public static AttributeSupplier.Builder createAttributes() { return stats(22, 4, 0.3, 5, 0.2, 20); }

		@Override
		protected void addAbilities(List<Ability> a) {
			a.add(Ability.of(70, 3, 9, leap(0.6)).anim(ACTION_LEAP));
		}

		@Override
		protected void onMeleeHit(ServerLevel level, LivingEntity target) {
			target.addEffect(new MobEffectInstance(MobEffects.POISON, 80, 0), this);
		}
	}

	/** Glowing Marsh: drags victims into the mud and leaves toxic clouds. */
	public static class BogLurker extends RebornMonster {
		public BogLurker(EntityType<? extends Monster> type, Level level) { super(type, level); }

		public static AttributeSupplier.Builder createAttributes() { return stats(28, 5, 0.24, 3, 0.3, 24); }

		@Override
		protected void addAbilities(List<Ability> a) {
			a.add(Ability.of(110, 4, 12, pull(1.1, dust(BOG, 1.2f))));
			a.add(Ability.of(150, 0, 7, cloud(2.5f, 120, MobEffects.POISON, 0)).delay(80));
		}
	}

	/** Crimson Grove: a scarecrow that blinks behind you and spreads fear. */
	public static class Scarecrow extends RebornMonster {
		public Scarecrow(EntityType<? extends Monster> type, Level level) { super(type, level); }

		public static AttributeSupplier.Builder createAttributes() { return stats(24, 4, 0.26, 2, 0, 28); }

		@Override
		protected void addAbilities(List<Ability> a) {
			a.add(Ability.of(110, 5, 16, blink(ParticleTypes.SMOKE)));
			a.add(Ability.of(140, 0, 7, aura(7, MobEffects.SLOWNESS, 80, 1, dust(PUMPKIN, 1.3f), SoundEvents.WITCH_AMBIENT)).delay(100));
		}
	}

	/** Jade Cliffs: a mantis that dashes through its prey. */
	public static class JadeMantis extends RebornMonster {
		public JadeMantis(EntityType<? extends Monster> type, Level level) { super(type, level); }

		public static AttributeSupplier.Builder createAttributes() { return stats(22, 6, 0.33, 3, 0.1, 24); }

		@Override
		protected void addAbilities(List<Ability> a) {
			a.add(Ability.of(70, 3, 10, dash(1.6, 5, dust(JADE, 1.2f))).anim(ACTION_LEAP));
		}

		@Override
		protected double chaseSpeed() { return 1.25; }
	}

	// ================================================================ bosses

	/** Boss of the Crystal Wastes. */
	public static class AmethystColossus extends RebornBoss {
		public AmethystColossus(EntityType<? extends Monster> type, Level level) { super(type, level, BossEvent.BossBarColor.PURPLE); }

		public static AttributeSupplier.Builder createAttributes() { return stats(320, 14, 0.24, 14, 1.0, 40); }

		@Override
		protected void addAbilities(List<Ability> a) {
			a.add(Ability.of(100, 0, 6, slam(5.5, 12, 1.2, dust(AMETHYST, 2.0f), MobEffects.SLOWNESS)).anim(ACTION_SLAM));
			a.add(Ability.of(120, 0, 16, shardRing(10, 4, 8, dust(AMETHYST, 1.6f), null)).noSight());
			a.add(Ability.of(320, 0, 24, summon(() -> ModEntities.CRYSTAL_CRAWLER, 3, 5)).delay(200));
			a.add(Ability.of(260, 0, 24, selfBuff(MobEffects.RESISTANCE, 100, 1, dust(AMETHYST, 2.0f))).enragedOnly());
		}
	}

	/** Boss of the Great Forest. */
	public static class ElderTreant extends RebornBoss {
		public ElderTreant(EntityType<? extends Monster> type, Level level) { super(type, level, BossEvent.BossBarColor.GREEN); }

		public static AttributeSupplier.Builder createAttributes() { return stats(340, 12, 0.22, 10, 1.0, 40); }

		@Override
		protected void addAbilities(List<Ability> a) {
			a.add(Ability.of(90, 2, 16, eruptionLine(12, 9, dust(LEAF, 1.8f), MobEffects.SLOWNESS, SoundEvents.ROOTED_DIRT_BREAK)));
			a.add(Ability.of(160, 0, 10, aura(9, MobEffects.WEAKNESS, 100, 1, ParticleTypes.SPORE_BLOSSOM_AIR, SoundEvents.BIG_DRIPLEAF_TILT_DOWN)));
			a.add(Ability.of(300, 0, 24, summon(() -> ModEntities.FOREST_GOBLIN, 3, 6)).delay(200));
			a.add(Ability.of(400, 0, 32, Abilities.heal(40, ParticleTypes.HAPPY_VILLAGER)).noSight());
			a.add(Ability.of(120, 0, 5, slam(4.5, 10, 1.4, dust(LEAF, 1.8f), null)).anim(ACTION_SLAM));
		}
	}

	/** Boss of the Volcanic Crags. */
	public static class MagmaTyrant extends RebornBoss {
		public MagmaTyrant(EntityType<? extends Monster> type, Level level) { super(type, level, BossEvent.BossBarColor.RED); }

		public static AttributeSupplier.Builder createAttributes() { return stats(320, 14, 0.24, 12, 1.0, 40); }

		@Override
		protected void addAbilities(List<Ability> a) {
			a.add(Ability.of(60, 4, 24, fireballs(3)));
			a.add(Ability.of(220, 0, 24, meteors(5)).noSight().delay(160));
			a.add(Ability.of(90, 0, 7, breath(7, 7, ParticleTypes.FLAME, true, null)));
			a.add(Ability.of(130, 0, 5, slam(5, 12, 1.2, ParticleTypes.LAVA, null)).anim(ACTION_SLAM));
		}
	}

	/** Boss of the Frost Fangs. */
	public static class YetiKing extends RebornBoss {
		public YetiKing(EntityType<? extends Monster> type, Level level) { super(type, level, BossEvent.BossBarColor.BLUE); }

		public static AttributeSupplier.Builder createAttributes() { return stats(340, 15, 0.26, 10, 1.0, 40); }

		@Override
		protected void addAbilities(List<Ability> a) {
			a.add(Ability.of(90, 0, 5, slam(5, 12, 1.0, ParticleTypes.SNOWFLAKE, MobEffects.SLOWNESS)).anim(ACTION_SLAM));
			a.add(Ability.of(80, 4, 18, eruptionLine(14, 8, ParticleTypes.ITEM_SNOWBALL, MobEffects.SLOWNESS, SoundEvents.GLASS_BREAK)));
			a.add(Ability.of(180, 0, 10, roar(10, 1.6, MobEffects.SLOWNESS)).anim(ACTION_ROAR));
			a.add(Ability.of(400, 0, 24, summon(() -> ModEntities.SNOW_TROLL, 1, 2)).delay(300));
		}
	}

	/** Boss of the Desert Oasis. */
	public static class ScorpionQueen extends RebornBoss {
		public ScorpionQueen(EntityType<? extends Monster> type, Level level) { super(type, level, BossEvent.BossBarColor.YELLOW); }

		public static AttributeSupplier.Builder createAttributes() { return stats(300, 12, 0.3, 12, 1.0, 40); }

		@Override
		protected void addAbilities(List<Ability> a) {
			a.add(Ability.of(80, 3, 14, leap(1.0)).anim(ACTION_LEAP));
			a.add(Ability.of(150, 0, 16, cloud(4f, 160, MobEffects.POISON, 1)));
			a.add(Ability.of(260, 0, 24, summon(() -> ModEntities.DESERT_SCORPION, 3, 6)).delay(180));
			a.add(Ability.of(110, 0, 5, slam(4, 9, 1.0, dust(SAND, 1.8f), MobEffects.POISON)).anim(ACTION_SLAM));
		}

		@Override
		protected void onMeleeHit(ServerLevel level, LivingEntity target) {
			target.addEffect(new MobEffectInstance(MobEffects.POISON, 100, 1), this);
		}
	}

	/** Boss of the Glowing Marsh. */
	public static class BogMother extends RebornBoss {
		public BogMother(EntityType<? extends Monster> type, Level level) { super(type, level, BossEvent.BossBarColor.GREEN); }

		public static AttributeSupplier.Builder createAttributes() { return stats(320, 10, 0.22, 8, 1.0, 40); }

		@Override
		protected void addAbilities(List<Ability> a) {
			a.add(Ability.of(120, 0, 18, cloud(5f, 200, MobEffects.POISON, 1)).noSight());
			a.add(Ability.of(100, 4, 16, pull(1.4, dust(BOG, 1.6f))));
			a.add(Ability.of(280, 0, 24, summon(() -> ModEntities.BOG_LURKER, 2, 4)).delay(160));
			a.add(Ability.of(400, 0, 32, Abilities.heal(50, dust(BOG, 2.0f))).noSight());
			a.add(Ability.of(140, 0, 9, aura(9, MobEffects.NAUSEA, 120, 0, ParticleTypes.SNEEZE, SoundEvents.SLIME_SQUISH)));
		}
	}

	/** Boss of the Crimson Grove. */
	public static class PumpkinKing extends RebornBoss {
		public PumpkinKing(EntityType<? extends Monster> type, Level level) { super(type, level, BossEvent.BossBarColor.YELLOW); }

		public static AttributeSupplier.Builder createAttributes() { return stats(300, 12, 0.28, 10, 1.0, 40); }

		@Override
		protected void addAbilities(List<Ability> a) {
			a.add(Ability.of(60, 4, 22, fireballs(4)));
			a.add(Ability.of(130, 5, 22, blink(ParticleTypes.LARGE_SMOKE)));
			a.add(Ability.of(280, 0, 24, summon(() -> ModEntities.SCARECROW, 2, 4)).delay(160));
			a.add(Ability.of(220, 0, 24, lightning()).enragedOnly());
			a.add(Ability.of(160, 0, 8, aura(8, MobEffects.BLINDNESS, 60, 0, dust(PUMPKIN, 1.8f), SoundEvents.WITCH_CELEBRATE)));
		}
	}

	/** Boss of the Jade Cliffs. */
	public static class JadeRonin extends RebornBoss {
		public JadeRonin(EntityType<? extends Monster> type, Level level) { super(type, level, BossEvent.BossBarColor.GREEN); }

		public static AttributeSupplier.Builder createAttributes() { return stats(280, 16, 0.34, 10, 0.9, 40); }

		@Override
		protected void addAbilities(List<Ability> a) {
			a.add(Ability.of(50, 3, 12, dash(2.0, 10, dust(JADE, 1.5f))).anim(ACTION_LEAP));
			a.add(Ability.of(110, 5, 20, blink(dust(JADE, 1.5f))));
			a.add(Ability.of(90, 2, 18, eruptionLine(14, 9, ParticleTypes.SWEEP_ATTACK, null, SoundEvents.PLAYER_ATTACK_SWEEP)));
			a.add(Ability.of(200, 0, 24, selfBuff(MobEffects.SPEED, 120, 1, dust(JADE, 1.5f))).enragedOnly());
		}

		@Override
		protected double chaseSpeed() { return 1.2; }
	}
}
