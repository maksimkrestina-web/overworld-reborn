package com.overworldreborn.client;

import com.mojang.blaze3d.vertex.PoseStack;
import com.overworldreborn.OverworldReborn;
import com.overworldreborn.entity.Colossus;
import net.minecraft.client.renderer.SubmitNodeCollector;
import net.minecraft.client.renderer.blockentity.BeaconRenderer;
import net.minecraft.client.renderer.culling.Frustum;
import net.minecraft.client.renderer.entity.EntityRendererProvider;
import net.minecraft.client.renderer.entity.state.LivingEntityRenderState;
import net.minecraft.client.renderer.state.CameraRenderState;
import net.minecraft.client.renderer.texture.OverlayTexture;
import org.jspecify.annotations.Nullable;
import net.minecraft.util.Mth;
import net.minecraft.world.phys.Vec3;
import org.joml.Quaternionf;
import org.joml.Vector3f;
import software.bernie.geckolib.constant.dataticket.DataTicket;
import software.bernie.geckolib.model.DefaultedEntityGeoModel;
import software.bernie.geckolib.renderer.GeoEntityRenderer;
import software.bernie.geckolib.renderer.base.GeoRenderState;
import software.bernie.geckolib.renderer.layer.builtin.AutoGlowingGeoLayer;

/** GeckoLib renderer for the Colossus, plus the amethyst prism beams that leave its chest core. */
public class ColossusRenderer<R extends LivingEntityRenderState & GeoRenderState> extends GeoEntityRenderer<Colossus, R> {
	private static final DataTicket<Integer> BEAM_STATE = DataTicket.create("overworld_reborn_beam_state", Integer.class);
	private static final DataTicket<Vec3> BEAM_FROM = DataTicket.create("overworld_reborn_beam_from", Vec3.class);
	private static final DataTicket<Vec3> BEAM_FIRST = DataTicket.create("overworld_reborn_beam_first", Vec3.class);
	private static final DataTicket<Vec3> BEAM_SECOND = DataTicket.create("overworld_reborn_beam_second", Vec3.class);
	/** From each standing pillar's crown to the chest, relative to the boss: pairs of start and end. */
	private static final DataTicket<Vec3[]> TETHERS = DataTicket.create("overworld_reborn_tethers", Vec3[].class);

	public ColossusRenderer(EntityRendererProvider.Context context) {
		super(context, new DefaultedEntityGeoModel<>(OverworldReborn.id("amethyst_colossus"), "head"));
		withRenderLayer(AutoGlowingGeoLayer::new);
		this.shadowRadius = 1.4f;
	}

	@Override
	protected float getDeathMaxRotation(GeoRenderState renderState) {
		return 0f;
	}

	/** Red when hit, but not for the whole five-second death: it cracks apart in its own colours. */
	@Override
	public int getPackedOverlay(Colossus entity, @Nullable Void related, float u, float partialTick) {
		return OverlayTexture.pack(OverlayTexture.u(u), OverlayTexture.v(entity.hurtTime > 0 && entity.deathTime == 0));
	}

	/** A beam reaches far past the body, so it must stay visible when the boss itself is off screen. */
	@Override
	public boolean shouldRender(Colossus entity, Frustum frustum, double camX, double camY, double camZ) {
		return entity.beamState() != Colossus.BEAM_OFF || !entity.pylonBases().isEmpty() || super.shouldRender(entity, frustum, camX, camY, camZ);
	}

	@Override
	public void extractRenderState(Colossus entity, R state, float partialTick) {
		super.extractRenderState(entity, state, partialTick);
		int beam = entity.beamState();
		state.addGeckolibData(BEAM_STATE, beam);
		var bases = entity.pylonBases();
		if (!bases.isEmpty() && !entity.isDeadOrDying()) {
			Vec3 me = entity.getPosition(partialTick);
			Vec3 chest = new Vec3(0, 3.0, 0);
			Vec3[] tethers = new Vec3[bases.size() * 2];
			for (int i = 0; i < bases.size(); i++) {
				tethers[i * 2] = Vec3.atBottomCenterOf(bases.get(i)).add(0, 2.7, 0).subtract(me);
				tethers[i * 2 + 1] = chest;
			}
			state.addGeckolibData(TETHERS, tethers);
		}
		if (beam == Colossus.BEAM_OFF) return;
		float yaw = entity.beamYaw(partialTick), pitch = entity.beamPitch(partialTick);
		boolean twin = beam == Colossus.BEAM_TWIN || beam == Colossus.BEAM_TWIN_AIM;
		// relative to the entity position, the same point the server traces the beam from
		state.addGeckolibData(BEAM_FROM, Colossus.coreOffset(yaw));
		state.addGeckolibData(BEAM_FIRST, Vec3.directionFromRotation(pitch, twin ? yaw - Colossus.TWIN_SPREAD : yaw)
				.scale(entity.beamLength(partialTick, false)));
		state.addGeckolibData(BEAM_SECOND, twin ? Vec3.directionFromRotation(pitch, yaw + Colossus.TWIN_SPREAD)
				.scale(entity.beamLength(partialTick, true)) : Vec3.ZERO);
	}

	@Override
	public void submit(R state, PoseStack poseStack, SubmitNodeCollector collector, CameraRenderState camera) {
		super.submit(state, poseStack, collector, camera);
		Vec3[] tethers = state.getGeckolibData(TETHERS);
		if (tethers != null) {
			float pulse = 0.5f + 0.5f * Mth.sin(state.ageInTicks * 0.3f);
			for (int i = 0; i + 1 < tethers.length; i += 2) {
				tether(poseStack, collector, tethers[i], tethers[i + 1].subtract(tethers[i]), state.ageInTicks * 4f, 0.03f + 0.02f * pulse);
			}
		}
		Integer beam = state.getGeckolibData(BEAM_STATE);
		if (beam == null || beam == Colossus.BEAM_OFF) return;
		Vec3 from = state.getGeckolibData(BEAM_FROM);
		float spin = state.ageInTicks * 6f;
		boolean aiming = beam == Colossus.BEAM_AIM || beam == Colossus.BEAM_TWIN_AIM;
		beam(poseStack, collector, from, state.getGeckolibData(BEAM_FIRST), aiming, spin);
		beam(poseStack, collector, from, state.getGeckolibData(BEAM_SECOND), aiming, spin);
	}

	/** A thin pulsing link of resonance from a pillar to the boss. */
	private static void tether(PoseStack poseStack, SubmitNodeCollector collector, Vec3 from, Vec3 d, float spin, float radius) {
		float len = (float) d.length();
		if (len < 0.5f) return;
		poseStack.pushPose();
		poseStack.translate(from.x, from.y, from.z);
		poseStack.mulPose(new Quaternionf().rotationTo(new Vector3f(0, 1, 0), new Vector3f((float) d.x, (float) d.y, (float) d.z).normalize()));
		int height = Mth.ceil(len);
		poseStack.scale(1f, len / height, 1f);
		poseStack.translate(-0.5, 0, -0.5);
		BeaconRenderer.submitBeaconBeam(poseStack, collector, BeaconRenderer.BEAM_LOCATION, 1.0f, spin, 0, height, 0xFFC86CFF, radius, radius * 2.2f);
		poseStack.popPose();
	}

	private static void beam(PoseStack poseStack, SubmitNodeCollector collector, Vec3 from, Vec3 d, boolean aiming, float spin) {
		if (from == null || d == null) return;
		float len = (float) d.length();
		if (len < 0.5f) return;
		poseStack.pushPose();
		poseStack.translate(from.x, from.y, from.z);
		poseStack.mulPose(new Quaternionf().rotationTo(new Vector3f(0, 1, 0), new Vector3f((float) d.x, (float) d.y, (float) d.z).normalize()));
		int height = Mth.ceil(len);
		poseStack.scale(1f, len / height, 1f);      // stop exactly where the damage stops
		poseStack.translate(-0.5, 0, -0.5);         // the beacon renderer centres itself on a block: undo that
		if (aiming) {          // thin flickering red line
			BeaconRenderer.submitBeaconBeam(poseStack, collector, BeaconRenderer.BEAM_LOCATION, 1.0f, spin, 0, height, 0xFFFF3A6E, 0.035f, 0.06f);
		} else {              // firing: bright core, saturated amethyst glow
			BeaconRenderer.submitBeaconBeam(poseStack, collector, BeaconRenderer.BEAM_LOCATION, 1.0f, spin, 0, height, 0xFFF4D8FF, 0.16f, 0.2f);
			BeaconRenderer.submitBeaconBeam(poseStack, collector, BeaconRenderer.BEAM_LOCATION, 1.0f, -spin * 1.5f, 0, height, 0xFFA42CFF, 0.28f, 0.42f);
		}
		poseStack.popPose();
	}
}
