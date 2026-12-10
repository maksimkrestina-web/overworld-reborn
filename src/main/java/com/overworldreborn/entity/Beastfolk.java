package com.overworldreborn.entity;

import software.bernie.geckolib.animatable.GeoEntity;
import software.bernie.geckolib.animatable.instance.AnimatableInstanceCache;
import software.bernie.geckolib.animatable.manager.AnimatableManager;
import software.bernie.geckolib.util.GeckoLibUtil;

import java.util.Optional;
import com.overworldreborn.OverworldReborn;
import net.minecraft.core.BlockPos;
import net.minecraft.core.component.DataComponents;
import net.minecraft.core.registries.Registries;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.tags.TagKey;
import net.minecraft.world.item.MapItem;
import net.minecraft.world.level.levelgen.structure.Structure;
import net.minecraft.world.level.saveddata.maps.MapDecorationTypes;
import net.minecraft.world.level.saveddata.maps.MapItemSavedData;

import com.overworldreborn.registry.ModBlocks;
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

		private static final String[] DUNGEONS = {"abandoned_observatory", "forgotten_crypt", "flame_forge", "root_sanctum"};

		/** A beastfolk "quest": an explorer map to the nearest dungeon of that kind (vanilla cartographer logic). */
		private MerchantOffer dungeonMap(ServerLevel level, String dungeon, int cost) {
			TagKey<Structure> tag = TagKey.create(Registries.STRUCTURE, OverworldReborn.id("on_beastfolk_maps/" + dungeon));
			BlockPos pos = level.findNearestMapStructure(tag, this.blockPosition(), 48, true);
			if (pos == null) return null;
			ItemStack map = MapItem.create(level, pos.getX(), pos.getZ(), (byte) 2, true, true);
			MapItem.renderBiomePreviewMap(level, map);
			MapItemSavedData.addTargetDecoration(map, pos, "+", MapDecorationTypes.RED_X);
			map.set(DataComponents.ITEM_NAME, Component.translatable("filled_map.overworld_reborn." + dungeon));
			return new MerchantOffer(new ItemCost(Items.EMERALD, cost), Optional.of(new ItemCost(Items.COMPASS)), map, 1, 10, 0.05f);
		}

		private void ensureTrades() {
			if (this.tradesReady || !(this.level() instanceof ServerLevel level)) return;
			MerchantOffers offers = this.getOffers();
			boolean ours = offers.size() >= 14 && offers.get(0).getResult().is(Items.EMERALD);
			if (!ours) {
				offers.clear();
				// the beastfolk buy what the wilds give
				offers.add(sell(Items.BONE, 10, new ItemStack(Items.EMERALD), 16));
				offers.add(sell(Items.LEATHER, 6, new ItemStack(Items.EMERALD), 16));
				offers.add(sell(ModItems.CRYSTAL_SHARD, 3, new ItemStack(Items.EMERALD, 2), 16));
				offers.add(sell(ModItems.SALAMANDER_SCALE, 2, new ItemStack(Items.EMERALD, 2), 16));
				offers.add(sell(ModBlocks.GLOW_CAP.asItem(), 4, new ItemStack(Items.EMERALD), 12));
				offers.add(sell(ModBlocks.EMBER_BLOOM.asItem(), 4, new ItemStack(Items.EMERALD), 12));
				// ...and sell what hunters need
				offers.add(sell(Items.EMERALD, 1, new ItemStack(Items.ARROW, 16), 12));
				offers.add(sell(Items.EMERALD, 2, new ItemStack(Items.COOKED_PORKCHOP, 6), 12));
				offers.add(sell(Items.EMERALD, 3, new ItemStack(ModItems.CRYSTAL_SHARD, 2), 12));
				offers.add(sell(Items.EMERALD, 2, new ItemStack(Items.HONEY_BOTTLE, 2), 8));
				offers.add(sell(Items.EMERALD, 12, new ItemStack(ModItems.WOLF_FANG_CHARM), 2));
				offers.add(sell(Items.EMERALD, 18, new ItemStack(ModItems.BEASTFOLK_CLOAK), 1));
				offers.add(sell(Items.EMERALD, 24, new ItemStack(ModItems.FOREST_HUNTER_BOW), 1));
				offers.add(new MerchantOffer(new ItemCost(Items.EMERALD, 1), Optional.of(new ItemCost(Items.BOOK)),
						com.overworldreborn.registry.ModFeatures.guideBook(), 4, 2, 0.05f));
				// maps to two of the four dungeons (searching is costly, so not all at once)
				int first = this.getRandom().nextInt(DUNGEONS.length);
				for (int k = 0; k < 2; k++) {
					MerchantOffer m = this.dungeonMap(level, DUNGEONS[(first + k * 2) % DUNGEONS.length], 8 + k * 4);
					if (m != null) offers.add(m);
				}
			}
			this.tradesReady = true;
		}

		@Override
		public InteractionResult mobInteract(Player player, InteractionHand hand) {
			this.ensureTrades();
			if (!this.level().isClientSide() && !this.isDeadOrDying()) this.triggerAnim("action", "cast");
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

	/** Beastfolk children: harmless, curious, run from danger. */
	public static class Child extends PathfinderMob implements GeoEntity {
		private final AnimatableInstanceCache geoCache = GeckoLibUtil.createInstanceCache(this);

		public Child(EntityType<? extends PathfinderMob> type, Level level) {
			super(type, level);
		}

		public static AttributeSupplier.Builder createAttributes() {
			return Mob.createMobAttributes().add(Attributes.MAX_HEALTH, 14).add(Attributes.MOVEMENT_SPEED, 0.3);
		}

		@Override
		protected void registerGoals() {
			this.goalSelector.addGoal(0, new FloatGoal(this));
			this.goalSelector.addGoal(1, new net.minecraft.world.entity.ai.goal.PanicGoal(this, 1.6));
			this.goalSelector.addGoal(5, new WaterAvoidingRandomStrollGoal(this, 0.6));
			this.goalSelector.addGoal(6, new LookAtPlayerGoal(this, Player.class, 8.0F));
			this.goalSelector.addGoal(7, new RandomLookAroundGoal(this));
		}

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

		@Override
		public boolean removeWhenFarAway(double distance) {
			return false;
		}
	}
}
