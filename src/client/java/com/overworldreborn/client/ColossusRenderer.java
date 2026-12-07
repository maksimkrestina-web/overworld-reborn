package com.overworldreborn.client;

import com.mojang.blaze3d.vertex.PoseStack;
import com.overworldreborn.OverworldReborn;
import com.overworldreborn.entity.Colossus;
import net.minecraft.client.renderer.SubmitNodeCollector;
import net.minecraft.client.renderer.blockentity.BeaconRenderer;
import net.minecraft.client.renderer.entity.EntityRendererProvider;
import net.minecraft.client.renderer.entity.state.LivingEntityRenderState;
import net.minecraft.client.renderer.state.CameraRenderState;
import net.minecraft.util.Mth;
import net.minecraft.world.phys.Vec3;
import org.joml.Quaternionf;
import org.joml.Vector3f;
import software.bernie.geckolib.constant.DataTickets;
import software.bernie.geckolib.constant.dataticket.DataTicket;
import software.bernie.geckolib.model.DefaultedEntityGeoModel;
import software.bernie.geckolib.renderer.GeoEntityRenderer;
import software.bernie.geckolib.renderer.base.GeoRenderState;
import software.bernie.geckolib.renderer.base.RenderPassInfo;
import software.bernie.geckolib.renderer.layer.builtin.AutoGlowingGeoLayer;

/** GeckoLib renderer for the Colossus, plus its amethyst prism beam drawn from the hand bone. */
public class ColossusRenderer<R extends LivingEntityRenderState & GeoRenderState> extends GeoEntityRenderer<Colossus, R> {
	public static final DataTicket<Vec3> HAND = DataTicket.create("overworld_reborn_colossus_hand", Vec3.class);
	private static final DataTicket<Integer> BEAM_STATE = DataTicket.create("overworld_reborn_beam_state", Integer.class);
	private static final DataTicket<Vec3> BEAM_FROM = DataTicket.create("overworld_reborn_beam_from", Vec3.class);
	private static final DataTicket<Vec3> BEAM_TO = DataTicket.create("overworld_reborn_beam_to", Vec3.class);

	public ColossusRenderer(EntityRendererProvider.Context context) {
		super(context, new DefaultedEntityGeoModel<>(OverworldReborn.id("amethyst_colossus"), "head"));
		withRenderLayer(AutoGlowingGeoLayer::new);
		this.shadowRadius = 1.4f;
	}

	@Override
	protected float getDeathMaxRotation(GeoRenderState renderState) {
		return 0f;
	}

	@Override
	public void preRenderPass(RenderPassInfo<R> renderPassInfo, SubmitNodeCollector renderTasks) {
		super.preRenderPass(renderPassInfo, renderTasks);
		renderPassInfo.addBonePositionListener("beam_origin", (worldPos, modelPos, localPos) -> {
			if (worldPos != null) {
				renderPassInfo.getGeckolibData(DataTickets.ANIMATABLE_MANAGER).setAnimatableData(HAND, worldPos);
			}
		});
	}

	@Override
	public void extractRenderState(Colossus entity, R state, float partialTick) {
		super.extractRenderState(entity, state, partialTick);
		int beam = entity.beamState();
		state.addGeckolibData(BEAM_STATE, beam);
		if (beam > 0) {
			Vec3 hand = entity.getAnimatableInstanceCache().getManagerForId(entity.getId()).getAnimatableData(HAND);
			if (hand == null || hand.distanceTo(entity.position()) > 8) hand = entity.approxHand(partialTick);
			Vec3 base = entity.getPosition(partialTick);
			state.addGeckolibData(BEAM_FROM, hand.subtract(base));
			state.addGeckolibData(BEAM_TO, entity.beamTarget().subtract(base));
		}
	}

	@Override
	public void submit(R state, PoseStack poseStack, SubmitNodeCollector collector, CameraRenderState camera) {
		super.submit(state, poseStack, collector, camera);
		Integer beam = state.getGeckolibData(BEAM_STATE);
		Vec3 from = state.getGeckolibData(BEAM_FROM);
		Vec3 to = state.getGeckolibData(BEAM_TO);
		if (beam == null || beam <= 0 || from == null || to == null) return;
		Vec3 d = to.subtract(from);
		float len = (float) d.length();
		if (len < 0.5f) return;
		poseStack.pushPose();
		poseStack.translate(from.x, from.y, from.z);
		poseStack.mulPose(new Quaternionf().rotationTo(new Vector3f(0, 1, 0), new Vector3f((float) d.x, (float) d.y, (float) d.z).normalize()));
		int height = Mth.ceil(len);
		float spin = state.ageInTicks * 6f;
		if (beam == 1) {      // aiming: thin flickering red line
			BeaconRenderer.submitBeaconBeam(poseStack, collector, BeaconRenderer.BEAM_LOCATION, 1.0f, spin, 0, height, 0xFFFF3A6E, 0.035f, 0.06f);
		} else {              // firing: bright core, saturated amethyst glow
			BeaconRenderer.submitBeaconBeam(poseStack, collector, BeaconRenderer.BEAM_LOCATION, 1.0f, spin, 0, height, 0xFFF4D8FF, 0.16f, 0.2f);
			BeaconRenderer.submitBeaconBeam(poseStack, collector, BeaconRenderer.BEAM_LOCATION, 1.0f, -spin * 1.5f, 0, height, 0xFFA42CFF, 0.28f, 0.42f);
		}
		poseStack.popPose();
	}
}
