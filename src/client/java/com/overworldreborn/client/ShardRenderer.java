package com.overworldreborn.client;

import com.overworldreborn.OverworldReborn;
import com.overworldreborn.entity.CrystalShard;
import net.minecraft.client.renderer.entity.EntityRendererProvider;
import net.minecraft.client.renderer.entity.state.EntityRenderState;
import software.bernie.geckolib.model.DefaultedEntityGeoModel;
import software.bernie.geckolib.renderer.GeoEntityRenderer;
import software.bernie.geckolib.renderer.base.GeoRenderState;
import software.bernie.geckolib.renderer.layer.builtin.AutoGlowingGeoLayer;

/** Spinning amethyst crystal projectile. */
public class ShardRenderer<R extends EntityRenderState & GeoRenderState> extends GeoEntityRenderer<CrystalShard, R> {
	public ShardRenderer(EntityRendererProvider.Context context) {
		super(context, new DefaultedEntityGeoModel<>(OverworldReborn.id("crystal_shard")));
		withRenderLayer(AutoGlowingGeoLayer::new);
	}
}
