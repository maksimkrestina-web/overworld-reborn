package com.overworldreborn.client;

import com.overworldreborn.OverworldReborn;
import com.overworldreborn.entity.CrystalShard;
import net.minecraft.client.renderer.entity.EntityRendererProvider;
import net.minecraft.client.renderer.entity.state.EntityRenderState;
import net.minecraft.resources.Identifier;
import software.bernie.geckolib.constant.dataticket.DataTicket;
import software.bernie.geckolib.model.DefaultedEntityGeoModel;
import software.bernie.geckolib.renderer.GeoEntityRenderer;
import software.bernie.geckolib.renderer.base.GeoRenderState;
import software.bernie.geckolib.renderer.layer.builtin.AutoGlowingGeoLayer;

/** Magic projectiles: amethyst crystal, soul bolt, molten ingot, star, poison bomb, frost shard. */
public class ShardRenderer<R extends EntityRenderState & GeoRenderState> extends GeoEntityRenderer<CrystalShard, R> {
	static final DataTicket<Integer> KIND = DataTicket.create("overworld_reborn_bolt_kind", Integer.class);
	private static final String[] MODELS = {"crystal_shard", "bolt_soul", "bolt_fire", "bolt_star", "bolt_poison", "bolt_frost"};

	public ShardRenderer(EntityRendererProvider.Context context) {
		super(context, new DefaultedEntityGeoModel<CrystalShard>(OverworldReborn.id("crystal_shard")) {
			private String name(GeoRenderState state) {
				int k = state.getOrDefaultGeckolibData(KIND, 0);
				return MODELS[Math.max(0, Math.min(MODELS.length - 1, k))];
			}

			@Override
			public Identifier getModelResource(GeoRenderState state) {
				return OverworldReborn.id("entity/" + name(state));
			}

			@Override
			public Identifier getTextureResource(GeoRenderState state) {
				return OverworldReborn.id("textures/entity/" + name(state) + ".png");
			}
		});
		withRenderLayer(AutoGlowingGeoLayer::new);
	}

	@Override
	public void extractRenderState(CrystalShard entity, R state, float partialTick) {
		super.extractRenderState(entity, state, partialTick);
		state.addGeckolibData(KIND, entity.kind().ordinal());
	}
}
