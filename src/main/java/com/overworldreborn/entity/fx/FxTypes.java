package com.overworldreborn.entity.fx;

import com.overworldreborn.OverworldReborn;
import net.minecraft.core.Registry;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.core.registries.Registries;
import net.minecraft.resources.ResourceKey;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.MobCategory;

/** Entity types of the boss effects. Positions are simulated on each client, so the server never re-sends them. */
public final class FxTypes {
	private static final ResourceKey<EntityType<?>> FX_KEY = ResourceKey.create(Registries.ENTITY_TYPE, OverworldReborn.id("colossus_fx"));
	private static final ResourceKey<EntityType<?>> HEAVE_KEY = ResourceKey.create(Registries.ENTITY_TYPE, OverworldReborn.id("heave_block"));

	public static final EntityType<ColossusFx> FX = Registry.register(BuiltInRegistries.ENTITY_TYPE, FX_KEY,
			EntityType.Builder.<ColossusFx>of(ColossusFx::new, MobCategory.MISC).sized(0.5f, 0.5f).clientTrackingRange(10)
					.updateInterval(1000).noSave().noSummon().fireImmune().build(FX_KEY));
	public static final EntityType<HeaveBlock> HEAVE = Registry.register(BuiltInRegistries.ENTITY_TYPE, HEAVE_KEY,
			EntityType.Builder.<HeaveBlock>of(HeaveBlock::new, MobCategory.MISC).sized(0.98f, 0.98f).clientTrackingRange(8)
					.updateInterval(1000).noSave().noSummon().fireImmune().build(HEAVE_KEY));

	private FxTypes() {
	}

	public static void init() {
	}
}
