package com.overworldreborn.entity;

import software.bernie.geckolib.animatable.GeoEntity;
import software.bernie.geckolib.animatable.instance.AnimatableInstanceCache;
import software.bernie.geckolib.animatable.manager.AnimatableManager;
import software.bernie.geckolib.util.GeckoLibUtil;

import java.util.Optional;

import com.overworldreborn.registry.ModItems;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.PathfinderMob;
import net.minecraft.world.entity.ai.attributes.AttributeSupplier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.ai.goal.FloatGoal;
import net.minecraft.world.entity.ai.goal.LookAtPlayerGoal;
import net.minecraft.world.entity.ai.goal.MeleeAttackGoal;
import net.minecraft.world.entity.ai.goal.RandomLookAroundGoal;
import net.minecraft.world.entity.ai.goal.WaterAvoidingRandomStrollGoal;
import net.minecraft.world.entity.ai.goal.target.HurtByTargetGoal;
import net.minecraft.world.entity.ai.goal.target.NearestAttackableTargetGoal;
import net.minecraft.world.entity.monster.Monster;
import net.minecraft.world.entity.npc.wanderingtrader.WanderingTrader;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.item.trading.ItemCost;
import net.minecraft.world.item.trading.MerchantOffer;
import net.minecraft.world.item.trading.MerchantOffers;
import net.minecraft.world.level.Level;

/** Beastfolk of the Great Forest: wolf-eared villagers and their warriors. */
public final class Beastfolk {
	private Beastfolk() {
	}

	/** Peaceful beastfolk who trade forest goods for emeralds. */
	public static class Trader extends WanderingTrader implements GeoEntity {
		private final AnimatableInstanceCache geoCache = GeckoLibUtil.createInstanceCache(this);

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

		private boolean tradesReady;

		public Trader(EntityType<? extends WanderingTrader> type, Level level) {
			super(type, level);
		}

		public static AttributeSupplier.Builder createAttributes() {
			return Mob.createMobAttributes().add(Attributes.MAX_HEALTH, 30).add(Attributes.MOVEMENT_SPEED, 0.5);
		}

		private static MerchantOffer sell(Item price, int count, ItemStack result, int uses) {
			return new MerchantOffer(new ItemCost(price, count), Optional.empty(), result, uses, 5, 0.05f);
		}

		private void ensureTrades() {
			if (this.tradesReady || this.level().isClientSide()) return;
			MerchantOffers offers = this.getOffers();
			boolean ours = !offers.isEmpty() && offers.get(0).getResult().is(Items.EMERALD);
			if (!ours) {
				offers.clear();
				offers.add(sell(Items.BONE, 10, new ItemStack(Items.EMERALD), 16));
				offers.add(sell(Items.LEATHER, 6, new ItemStack(Items.EMERALD), 16));
				offers.add(sell(Items.SPIDER_EYE, 4, new ItemStack(Items.EMERALD), 16));
				offers.add(sell(ModItems.CRYSTAL_SHARD, 2, new ItemStack(Items.EMERALD), 16));
				offers.add(sell(Items.EMERALD, 1, new ItemStack(Items.ARROW, 16), 12));
				offers.add(sell(Items.EMERALD, 2, new ItemStack(Items.COOKED_PORKCHOP, 6), 12));
				offers.add(sell(Items.EMERALD, 2, new ItemStack(Items.HONEY_BOTTLE, 2), 8));
				offers.add(sell(Items.EMERALD, 3, new ItemStack(Items.JUNGLE_SAPLING, 4), 8));
				offers.add(sell(Items.EMERALD, 12, new ItemStack(ModItems.WOLF_FANG_CHARM), 2));
				offers.add(sell(Items.EMERALD, 18, new ItemStack(ModItems.BEASTFOLK_CLOAK), 1));
				offers.add(sell(Items.EMERALD, 24, new ItemStack(ModItems.FOREST_HUNTER_BOW), 1));
			}
			this.tradesReady = true;
		}

		@Override
		public InteractionResult mobInteract(Player player, InteractionHand hand) {
			this.ensureTrades();
			return super.mobInteract(player, hand);
		}

		@Override
		public boolean removeWhenFarAway(double distance) {
			return false;
		}
	}

	/** Beastfolk warriors guard villages and attack monsters (and anyone who hurts them). */
	public static class Warrior extends PathfinderMob implements GeoEntity {
		@Override
		public boolean doHurtTarget(net.minecraft.server.level.ServerLevel level, net.minecraft.world.entity.Entity target) {
			boolean hit = super.doHurtTarget(level, target);
			if (hit) this.triggerAnim("action", "attack");
			return hit;
		}

		private final AnimatableInstanceCache geoCache = GeckoLibUtil.createInstanceCache(this);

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

		public Warrior(EntityType<? extends PathfinderMob> type, Level level) {
			super(type, level);
		}

		public static AttributeSupplier.Builder createAttributes() {
			return Mob.createMobAttributes()
					.add(Attributes.MAX_HEALTH, 40)
					.add(Attributes.ATTACK_DAMAGE, 7)
					.add(Attributes.MOVEMENT_SPEED, 0.32)
					.add(Attributes.ARMOR, 6)
					.add(Attributes.FOLLOW_RANGE, 24);
		}

		@Override
		protected void registerGoals() {
			this.goalSelector.addGoal(0, new FloatGoal(this));
			this.goalSelector.addGoal(2, new MeleeAttackGoal(this, 1.2, true));
			this.goalSelector.addGoal(5, new WaterAvoidingRandomStrollGoal(this, 0.7));
			this.goalSelector.addGoal(6, new LookAtPlayerGoal(this, Player.class, 10.0F));
			this.goalSelector.addGoal(7, new RandomLookAroundGoal(this));
			this.targetSelector.addGoal(1, new HurtByTargetGoal(this).setAlertOthers(Warrior.class));
			this.targetSelector.addGoal(2, new NearestAttackableTargetGoal<>(this, Monster.class, true));
		}

		@Override
		public boolean removeWhenFarAway(double distance) {
			return false;
		}
	}
}
