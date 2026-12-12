package com.overworldreborn.client;

import com.overworldreborn.client.fx.CinemaClient;
import com.overworldreborn.client.fx.FxRenderer;
import com.overworldreborn.client.fx.HeaveRenderer;
import com.overworldreborn.client.lexicon.LexiconScreen;
import com.overworldreborn.entity.fx.FxTypes;
import com.overworldreborn.item.LexiconItem;
import net.fabricmc.api.ClientModInitializer;
import net.minecraft.client.Minecraft;
import net.minecraft.client.renderer.entity.EntityRenderers;

public class OverworldRebornClient implements ClientModInitializer {
	@Override
	public void onInitializeClient() {
		ClientRegistry.init();
		ModBlocksClient.init();
		EntityRenderers.register(FxTypes.FX, FxRenderer::new);
		EntityRenderers.register(FxTypes.HEAVE, HeaveRenderer::new);
		CinemaClient.init();
		LexiconItem.opener = () -> Minecraft.getInstance().setScreen(new LexiconScreen());
	}
}
