package com.overworldreborn.client.fx;

import net.minecraft.client.renderer.culling.Frustum;
import net.minecraft.client.renderer.entity.EntityRendererProvider;
import net.minecraft.client.renderer.entity.FallingBlockRenderer;
import net.minecraft.client.renderer.entity.state.FallingBlockRenderState;
import net.minecraft.world.entity.item.FallingBlockEntity;
import net.minecraft.world.phys.Vec3;

/** The vanilla falling block renderer, drawn one block lower (see HeaveBlock) and never hidden by the floor it copies. */
public class HeaveRenderer extends FallingBlockRenderer {
	private static final Vec3 DOWN = new Vec3(0, -1, 0);

	public HeaveRenderer(EntityRendererProvider.Context context) {
		super(context);
		this.shadowRadius = 0;
	}

	@Override
	public boolean shouldRender(FallingBlockEntity entity, Frustum frustum, double x, double y, double z) {
		return entity.shouldRender(x, y, z) && frustum.isVisible(entity.getBoundingBox().inflate(0.5).move(0, -1, 0));
	}

	@Override
	public Vec3 getRenderOffset(FallingBlockRenderState state) {
		return DOWN;
	}
}
