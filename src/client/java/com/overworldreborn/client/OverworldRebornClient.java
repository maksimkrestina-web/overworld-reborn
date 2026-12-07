package com.overworldreborn.client;

import net.fabricmc.api.ClientModInitializer;

public class OverworldRebornClient implements ClientModInitializer {
	@Override
	public void onInitializeClient() {
		ClientRegistry.init();
		ModBlocksClient.init();
	}
}
