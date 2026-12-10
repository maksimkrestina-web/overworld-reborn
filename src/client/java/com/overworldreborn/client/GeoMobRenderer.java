package com.overworldreborn.client;

import com.overworldreborn.OverworldReborn;
import com.overworldreborn.entity.MobAnims;
import net.minecraft.client.renderer.entity.EntityRendererProvider;
import net.minecraft.client.renderer.entity.state.LivingEntityRenderState;
import net.minecraft.resources.Identifier;
import net.minecraft.world.entity.Mob;
import software.bernie.geckolib.animatable.GeoAnimatable;
import software.bernie.geckolib.constant.dataticket.DataTicket;
import software.bernie.geckolib.model.DefaultedEntityGeoModel;
import software.bernie.geckolib.renderer.GeoEntityRenderer;
import software.bernie.geckolib.renderer.base.GeoRenderState;
import software.bernie.geckolib.renderer.layer.builtin.AutoGlowingGeoLayer;

/** Generic GeckoLib renderer for the mod's mobs: model/animations/texture by entity name, glowmask for eyes and crystals.
 * Mobs with variants pick one of several textures, fixed per individual (from its UUID). */
public class GeoMobRenderer<T extends Mob & GeoAnimatable, R extends LivingEntityRenderState & GeoRenderState> extends GeoEntityRenderer<T, R> {
	private static final DataTicket<Integer> VARIANT = DataTicket.create("overworld_reborn_variant", Integer.class);
	private final int variants;
	private final boolean boss;

	public GeoMobRenderer(EntityRendererProvider.Context context, String name, float shadow) {
		this(context, name, shadow, 1);
	}

	public GeoMobRenderer(EntityRendererProvider.Context context, String name, float shadow, int variants) {
		super(context, new DefaultedEntityGeoModel<T>(OverworldReborn.id(name), "head") {
			private String model(int v) {
				return MobAnims.modelFor(name, v);
			}

			@Override
			public Identifier getModelResource(GeoRenderState state) {
				int v = state.getOrDefaultGeckolibData(VARIANT, 0);
				return variants > 1 ? OverworldReborn.id("entity/" + model(v)) : super.getModelResource(state);
			}

			@Override
			public Identifier getTextureResource(GeoRenderState state) {
				int v = state.getOrDefaultGeckolibData(VARIANT, 0);
				return variants > 1 ? OverworldReborn.id("textures/entity/" + model(v) + ".png") : super.getTextureResource(state);
			}

			@Override
			public Identifier getAnimationResource(T animatable) {
				return variants > 1 ? OverworldReborn.id("entity/" + MobAnims.modelOf(animatable)) : super.getAnimationResource(animatable);
			}
		});
		this.variants = variants;
		this.boss = java.util.Set.of("forgotten_king", "goblin_chieftain", "forge_keeper", "star_warden").contains(name);
		withRenderLayer(AutoGlowingGeoLayer::new);
		this.shadowRadius = shadow;
	}

	@Override
	protected float getDeathMaxRotation(GeoRenderState renderState) {
		return 0f;
	}

	@Override
	public void extractRenderState(T entity, R state, float partialTick) {
		super.extractRenderState(entity, state, partialTick);
		if (this.variants > 1) state.addGeckolibData(VARIANT, MobAnims.variantOf(entity));
	}
}
