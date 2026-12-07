package com.overworldreborn.client;

import com.overworldreborn.OverworldReborn;
import net.minecraft.client.renderer.entity.EntityRendererProvider;
import net.minecraft.client.renderer.entity.state.LivingEntityRenderState;
import net.minecraft.world.entity.Mob;
import software.bernie.geckolib.animatable.GeoAnimatable;
import software.bernie.geckolib.model.DefaultedEntityGeoModel;
import software.bernie.geckolib.renderer.GeoEntityRenderer;
import software.bernie.geckolib.renderer.base.GeoRenderState;
import software.bernie.geckolib.renderer.layer.builtin.AutoGlowingGeoLayer;

/** Generic GeckoLib renderer for the mod's mobs: model/animations/texture by entity name, glowmask for eyes and crystals. */
public class GeoMobRenderer<T extends Mob & GeoAnimatable, R extends LivingEntityRenderState & GeoRenderState> extends GeoEntityRenderer<T, R> {
	public GeoMobRenderer(EntityRendererProvider.Context context, String name, float shadow) {
		super(context, new DefaultedEntityGeoModel<>(OverworldReborn.id(name), "head"));
		withRenderLayer(AutoGlowingGeoLayer::new);
		this.shadowRadius = shadow;
	}
}
