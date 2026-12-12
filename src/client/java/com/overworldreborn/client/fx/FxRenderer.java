package com.overworldreborn.client.fx;

import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.math.Axis;
import com.overworldreborn.OverworldReborn;
import com.overworldreborn.entity.fx.ColossusFx;
import net.minecraft.client.renderer.entity.EntityRendererProvider;
import net.minecraft.client.renderer.entity.state.EntityRenderState;
import net.minecraft.client.renderer.rendertype.RenderType;
import net.minecraft.client.renderer.rendertype.RenderTypes;
import net.minecraft.resources.Identifier;
import net.minecraft.util.ARGB;
import net.minecraft.util.Mth;
import net.minecraft.world.phys.AABB;
import org.jspecify.annotations.Nullable;
import software.bernie.geckolib.constant.dataticket.DataTicket;
import software.bernie.geckolib.model.DefaultedEntityGeoModel;
import software.bernie.geckolib.renderer.GeoEntityRenderer;
import software.bernie.geckolib.renderer.base.GeoRenderState;
import software.bernie.geckolib.renderer.base.RenderPassInfo;
import software.bernie.geckolib.renderer.layer.builtin.AutoGlowingGeoLayer;

/** Draws every {@link ColossusFx}: picks the model by kind and sizes, tilts and fades it as it ages. */
public class FxRenderer<R extends EntityRenderState & GeoRenderState> extends GeoEntityRenderer<ColossusFx, R> {
	private static final DataTicket<Integer> KIND = DataTicket.create("overworld_reborn_fx_kind", Integer.class);
	/** x, y, z scale and the tilt in degrees. */
	private static final DataTicket<float[]> SHAPE = DataTicket.create("overworld_reborn_fx_shape", float[].class);

	public FxRenderer(EntityRendererProvider.Context context) {
		super(context, new DefaultedEntityGeoModel<ColossusFx>(OverworldReborn.id("colossus_fx")) {
			private String model(GeoRenderState state) {
				int k = state.getOrDefaultGeckolibData(KIND, 0);
				return ColossusFx.Kind.values()[Mth.clamp(k, 0, ColossusFx.Kind.values().length - 1)].model;
			}

			@Override
			public Identifier getModelResource(GeoRenderState state) {
				return OverworldReborn.id("entity/" + model(state));
			}

			@Override
			public Identifier getTextureResource(GeoRenderState state) {
				return OverworldReborn.id("textures/entity/" + model(state) + ".png");
			}

			@Override
			public Identifier getAnimationResource(ColossusFx animatable) {
				return OverworldReborn.id("entity/colossus_fx");
			}
		});
		withRenderLayer(new AutoGlowingGeoLayer<>(this) {
			@Override
			protected @Nullable RenderType getRenderType(R state) {
				return solid(state) ? super.getRenderType(state) : null;     // the flat effects have no glow texture
			}
		});
		this.shadowRadius = 0;
	}

	private static boolean solid(GeoRenderState state) {
		int k = state.getOrDefaultGeckolibData(KIND, 0);
		return ColossusFx.Kind.values()[Mth.clamp(k, 0, ColossusFx.Kind.values().length - 1)].solid;
	}

	@Override
	protected AABB getBoundingBoxForCulling(ColossusFx fx) {
		double r = Math.max(fx.size(), fx.lengthValue()) * (fx.kind() == ColossusFx.Kind.VORTEX ? 5 : 3) + 1;
		return fx.getBoundingBox().inflate(r, r * 0.6 + 2, r);
	}

	private static int mix(int a, int b, float t) {
		return ARGB.color(Mth.lerpInt(t, ARGB.alpha(a), ARGB.alpha(b)), Mth.lerpInt(t, ARGB.red(a), ARGB.red(b)),
				Mth.lerpInt(t, ARGB.green(a), ARGB.green(b)), Mth.lerpInt(t, ARGB.blue(a), ARGB.blue(b)));
	}

	private static float smooth(float f) {
		f = Mth.clamp(f, 0, 1);
		return f * f * (3 - 2 * f);
	}

	@Override
	public void extractRenderState(ColossusFx fx, R state, float partialTick) {
		super.extractRenderState(fx, state, partialTick);
		ColossusFx.Kind kind = fx.kind();
		state.addGeckolibData(KIND, kind.ordinal());
		float age = fx.age() + partialTick, size = fx.size(), len = fx.lengthValue();
		float timer = fx.timerTicks(), life = fx.life();
		float[] shape = {size, size, size, fx.tiltDegrees()};
		switch (kind) {
			case RUNE -> shape[1] = 1;
			case LINE -> {
				shape[1] = 1;
				shape[2] = len;
			}
			case ORB -> {
				float s = size * (0.25f + 0.75f * smooth(age / timer));
				if (age > life - 6) s *= Math.max(0, (life - age) / 6f);
				shape[0] = shape[1] = shape[2] = s;
			}
			case VORTEX -> {
				float s = size * (1 - 0.55f * smooth(age / timer));
				shape[0] = shape[2] = s;
				shape[1] = size;
			}
			case RING -> {
				float f = Mth.clamp(age / life, 0, 1);
				float grow = timer <= 1 ? f : 1 - (1 - f) * (1 - f) * (1 - f);
				float r = 0.6f + (len - 0.6f) * grow;
				shape[0] = shape[2] = r;
				shape[1] = size * (1.4f - 0.9f * f);
			}
			default -> {
			}
		}
		state.addGeckolibData(SHAPE, shape);
	}

	@Override
	public int getRenderColor(ColossusFx fx, @Nullable Void related, float partialTick) {
		if (fx.kind().solid) return super.getRenderColor(fx, related, partialTick);
		float age = fx.age() + partialTick, life = fx.life();
		float alpha = Math.min(1, age / 3f) * Mth.clamp((life - age) / 6f, 0, 1);
		int color = fx.colorValue();
		if (fx.kind() == ColossusFx.Kind.RUNE || fx.kind() == ColossusFx.Kind.LINE) {
			float since = age - fx.timerTicks();             // the moment it strikes: a bright white flash
			if (since >= 0 && since < 5) color = mix(color, 0xFFFFFFFF, 1 - since / 5f);
			else if (since < 0) alpha *= 0.55f + 0.45f * (0.5f + 0.5f * Mth.sin(age * 0.6f));
		}
		if (fx.kind() == ColossusFx.Kind.RING) alpha *= 1 - Mth.clamp(age / life, 0, 1) * 0.7f;
		return ARGB.color(Mth.clamp((int) (ARGB.alpha(color) * alpha), 0, 255), color);
	}

	@Override
	public @Nullable RenderType getRenderType(R state, Identifier texture) {
		return solid(state) ? super.getRenderType(state, texture) : RenderTypes.entityTranslucentEmissive(texture);
	}

	@Override
	public void adjustRenderPose(RenderPassInfo<R> pass) {
		super.adjustRenderPose(pass);
		float[] shape = pass.renderState().getGeckolibData(SHAPE);
		if (shape == null) return;
		PoseStack pose = pass.poseStack();
		if (shape[3] != 0) pose.mulPose(Axis.XP.rotationDegrees(shape[3]));
		pose.scale(shape[0], shape[1], shape[2]);
	}
}
