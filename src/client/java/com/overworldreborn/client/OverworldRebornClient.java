package com.overworldreborn.client;

import com.overworldreborn.client.lexicon.LexiconScreen;
import com.overworldreborn.item.LexiconItem;
import net.fabricmc.api.ClientModInitializer;
import net.minecraft.client.Minecraft;

public class OverworldRebornClient implements ClientModInitializer {
	@Override
	public void onInitializeClient() {
		ClientRegistry.init();
		ModBlocksClient.init();
		LexiconItem.opener = () -> Minecraft.getInstance().setScreen(new LexiconScreen());
	}
}
