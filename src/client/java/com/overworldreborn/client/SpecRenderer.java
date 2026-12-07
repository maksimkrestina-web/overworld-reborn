package com.overworldreborn.client;

import com.mojang.blaze3d.vertex.PoseStack;
import com.overworldreborn.OverworldReborn;
import com.overworldreborn.entity.RebornMonster;
import net.minecraft.client.model.geom.ModelLayerLocation;
import net.minecraft.client.renderer.entity.EntityRendererProvider;
import net.minecraft.client.renderer.entity.MobRenderer;
import net.minecraft.resources.Identifier;
import net.minecraft.world.entity.Mob;

/** Renders any mod creature with its {@link SpecModel}, texture variants and size. */
public class SpecRenderer<E extends Mob> extends MobRenderer<E, SpecRenderState, SpecModel> {
	private final Identifier[] textures;
	private final float modelScale;

	public SpecRenderer(EntityRendererProvider.Context context, String name, float shadow, float modelScale, int variants) {
		super(context, new SpecModel(context.bakeLayer(layer(name)), ModelSpec.get(name)), shadow);
		this.modelScale = modelScale;
		this.textures = new Identifier[variants];
		for (int i = 0; i < variants; i++) {
			this.textures[i] = OverworldReborn.id("textures/entity/" + name + (i == 0 ? "" : "_" + i) + ".png");
		}
	}

	public static ModelLayerLocation layer(String name) {
		return new ModelLayerLocation(OverworldReborn.id(name), "main");
	}

	@Override
	public SpecRenderState createRenderState() {
		return new SpecRenderState();
	}

	@Override
	public void extractRenderState(E entity, SpecRenderState state, float partialTick) {
		super.extractRenderState(entity, state, partialTick);
		state.attackAnim = entity.getAttackAnim(partialTick);
		state.action = entity instanceof RebornMonster monster ? monster.getAction() : 0;
		state.hurt = entity.hurtTime > 0 ? (entity.hurtTime - partialTick) / 10.0f : 0.0f;
		state.variant = Math.floorMod(entity.getUUID().hashCode(), this.textures.length);
	}

	@Override
	public Identifier getTextureLocation(SpecRenderState state) {
		return this.textures[state.variant];
	}

	@Override
	protected void scale(SpecRenderState state, PoseStack poseStack) {
		float s = state.isBaby ? this.modelScale * 0.5f : this.modelScale;
		poseStack.scale(s, s, s);
	}
}
