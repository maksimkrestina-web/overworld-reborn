package com.overworldreborn.client.fx;

import com.overworldreborn.OverworldReborn;
import com.overworldreborn.entity.fx.CinemaPayload;
import net.fabricmc.fabric.api.client.event.lifecycle.v1.ClientTickEvents;
import net.fabricmc.fabric.api.client.networking.v1.ClientPlayNetworking;
import net.fabricmc.fabric.api.client.rendering.v1.hud.HudElementRegistry;
import net.minecraft.client.DeltaTracker;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.util.ARGB;
import net.minecraft.util.Mth;

/**
 * Camera shake, screen flashes and cinema bars. The shake is "trauma" based: hits add trauma, it drains away,
 * and the camera turns by trauma squared times smooth noise. Scaled by the vanilla "Distortion Effects" option.
 */
public final class CinemaClient {
	private static final float MAX_YAW = 5.5f, MAX_PITCH = 4f;
	private static float trauma, drain;
	private static int time;
	private static int flashColor, flashTicks, flashTotal;
	private static int barsTicks;
	private static float bars, barsO;

	private CinemaClient() {
	}

	public static void init() {
		ClientPlayNetworking.registerGlobalReceiver(CinemaPayload.TYPE, (payload, context) -> receive(payload));
		ClientTickEvents.END_CLIENT_TICK.register(CinemaClient::tick);
		HudElementRegistry.addLast(OverworldReborn.id("cinema"), CinemaClient::render);
	}

	private static void receive(CinemaPayload p) {
		int ticks = Math.max(1, p.ticks());
		switch (p.effect()) {
			case CinemaPayload.SHAKE -> {
				trauma = Math.min(1.5f, Math.max(trauma, p.strength()));
				drain = Math.max(trauma / ticks, 0.005f);
			}
			case CinemaPayload.FLASH -> {
				flashColor = p.color();
				flashTicks = flashTotal = ticks;
			}
			case CinemaPayload.BARS -> barsTicks = Math.max(barsTicks, ticks);
			default -> {
			}
		}
	}

	private static void tick(Minecraft mc) {
		if (mc.isPaused()) return;
		if (mc.level == null) {
			trauma = 0;
			flashTicks = barsTicks = 0;
			bars = barsO = 0;
			return;
		}
		time++;
		trauma = Math.max(0, trauma - drain);
		if (flashTicks > 0) flashTicks--;
		if (barsTicks > 0) barsTicks--;
		barsO = bars;
		bars += ((barsTicks > 0 ? 1 : 0) - bars) * 0.2f;
		if (bars < 0.002f) bars = 0;
	}

	private static float amount() {
		if (trauma <= 0) return 0;
		return trauma * trauma * Minecraft.getInstance().options.screenEffectScale().get().floatValue();
	}

	private static float noise(float t, float seed) {
		return Mth.sin(t * 1.7f + seed) * 0.5f + Mth.sin(t * 3.9f + seed * 2.3f) * 0.3f + Mth.sin(t * 8.3f + seed * 4.1f) * 0.2f;
	}

	public static float shakeYaw(float partialTick) {
		float a = amount();
		return a == 0 ? 0 : MAX_YAW * a * noise(time + partialTick, 0.7f);
	}

	public static float shakePitch(float partialTick) {
		float a = amount();
		return a == 0 ? 0 : MAX_PITCH * a * noise(time + partialTick, 3.1f);
	}

	private static void render(GuiGraphics g, DeltaTracker delta) {
		float pt = delta.getGameTimeDeltaPartialTick(false);
		int w = g.guiWidth(), h = g.guiHeight();
		if (flashTicks > 0 && flashTotal > 0) {
			float f = Mth.clamp((flashTicks - pt) / flashTotal, 0, 1);
			int a = (int) (ARGB.alpha(flashColor) * f * f);
			if (a > 0) g.fill(0, 0, w, h, ARGB.color(a, flashColor));
		}
		float b = Mth.lerp(pt, barsO, bars);
		if (b > 0) {
			int bh = Math.round(h * 0.12f * (b * b * (3 - 2 * b)));
			g.fill(0, 0, w, bh, 0xFF000000);
			g.fill(0, h - bh, w, h, 0xFF000000);
		}
	}
}
