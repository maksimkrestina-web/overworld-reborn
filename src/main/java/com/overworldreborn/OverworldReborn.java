package com.overworldreborn;

import com.overworldreborn.entity.fx.Cinema;
import com.overworldreborn.entity.fx.FxTypes;
import com.overworldreborn.registry.ModBlocks;
import com.overworldreborn.registry.ModEntities;
import com.overworldreborn.registry.ModFeatures;
import com.overworldreborn.registry.ModItems;
import com.overworldreborn.registry.ModSounds;
import net.fabricmc.api.ModInitializer;
import net.minecraft.resources.Identifier;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

public class OverworldReborn implements ModInitializer {
	public static final String MOD_ID = "overworld_reborn";
	public static final Logger LOGGER = LoggerFactory.getLogger(MOD_ID);

	public static Identifier id(String path) {
		return Identifier.fromNamespaceAndPath(MOD_ID, path);
	}

	@Override
	public void onInitialize() {
		ModSounds.init();
		ModBlocks.init();
		ModEntities.init();
		FxTypes.init();
		Cinema.init();
		ModItems.init();
		ModFeatures.init();
		LOGGER.info("Overworld Reborn loaded");
	}
}
