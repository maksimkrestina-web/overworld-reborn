package com.overworldreborn.entity;

import java.util.Map;

import software.bernie.geckolib.animatable.GeoEntity;
import software.bernie.geckolib.animatable.instance.AnimatableInstanceCache;
import software.bernie.geckolib.animatable.manager.AnimatableManager;
import software.bernie.geckolib.util.GeckoLibUtil;

import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.AgeableMob;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntitySpawnReason;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.ai.attributes.AttributeSupplier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.ai.goal.BreedGoal;
import net.minecraft.world.entity.ai.goal.FloatGoal;
import net.minecraft.world.entity.ai.goal.FollowParentGoal;
import net.minecraft.world.entity.ai.goal.LookAtPlayerGoal;
import net.minecraft.world.entity.ai.goal.PanicGoal;
import net.minecraft.world.entity.ai.goal.RandomLookAroundGoal;
import net.minecraft.world.entity.ai.goal.TemptGoal;
import net.minecraft.world.entity.ai.goal.WaterAvoidingRandomStrollGoal;
import net.minecraft.world.entity.animal.Animal;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.item.crafting.Ingredient;
import net.minecraft.world.level.Level;
import org.jspecify.annotations.Nullable;

/** Peaceful, breedable wildlife of the new biomes. */
public final class ModCreatures {
	private static final Map<String, Item> FOOD = Map.of(
			"forest_deer", Items.APPLE,
			"crystal_beetle", Items.AMETHYST_SHARD,
			"ash_boar", Items.BEETROOT,
			"snow_hare", Items.CARROT,
			"sand_fennec", Items.SWEET_BERRIES,
			"bog_capybara", Items.MELON_SLICE,
			"jade_red_panda", Items.BAMBOO);

	public static AttributeSupplier.Builder attrs(double health, double speed) {
		return Mob.createMobAttributes()
				.add(Attributes.MAX_HEALTH, health)
				.add(Attributes.MOVEMENT_SPEED, speed)
				.add(Attributes.TEMPT_RANGE, 10);
	}

	public static class Critter extends Animal implements GeoEntity {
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

		public Critter(EntityType<? extends Critter> type, Level level) {
			super(type, level);
		}

		private Item food() {
			return FOOD.getOrDefault(BuiltInRegistries.ENTITY_TYPE.getKey(this.getType()).getPath(), Items.WHEAT);
		}

		@Override
		protected void registerGoals() {
			this.goalSelector.addGoal(0, new FloatGoal(this));
			this.goalSelector.addGoal(1, new PanicGoal(this, 1.8));
			this.goalSelector.addGoal(2, new BreedGoal(this, 1.0));
			this.goalSelector.addGoal(3, new TemptGoal(this, 1.2, Ingredient.of(this.food()), false));
			this.goalSelector.addGoal(4, new FollowParentGoal(this, 1.1));
			this.goalSelector.addGoal(5, new WaterAvoidingRandomStrollGoal(this, 1.0));
			this.goalSelector.addGoal(6, new LookAtPlayerGoal(this, Player.class, 6.0f));
			this.goalSelector.addGoal(7, new RandomLookAroundGoal(this));
		}

		@Override
		public boolean isFood(ItemStack stack) {
			return stack.is(this.food());
		}

		@Override
		public @Nullable AgeableMob getBreedOffspring(ServerLevel level, AgeableMob partner) {
			Entity child = this.getType().create(level, EntitySpawnReason.BREEDING);
			return child instanceof AgeableMob mob ? mob : null;
		}
	}
}
