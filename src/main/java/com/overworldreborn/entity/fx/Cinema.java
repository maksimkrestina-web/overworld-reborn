package com.overworldreborn.entity.fx;

import net.fabricmc.fabric.api.networking.v1.PayloadTypeRegistry;
import net.fabricmc.fabric.api.networking.v1.ServerPlayNetworking;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.phys.Vec3;

/** Server side of the camera effects. Strength falls off with distance from where it happened. */
public final class Cinema {
	private Cinema() {
	}

	public static void init() {
		PayloadTypeRegistry.playS2C().register(CinemaPayload.TYPE, CinemaPayload.CODEC);
	}

	/** {@code strength} 0..1.5: 0.2 a rumble, 0.6 a heavy blow, 1.2 the ground breaking. */
	public static void shake(ServerLevel level, Vec3 at, double radius, float strength, int ticks) {
		for (ServerPlayer p : level.players()) {
			double d = p.position().distanceTo(at);
			if (d > radius) continue;
			send(p, new CinemaPayload(CinemaPayload.SHAKE, strength * (float) (1 - 0.75 * d / radius), ticks, 0));
		}
	}

	/** A full-screen flash of {@code argb} (the alpha is the peak) fading over {@code ticks}. */
	public static void flash(ServerLevel level, Vec3 at, double radius, int argb, int ticks) {
		for (ServerPlayer p : level.players()) {
			if (p.position().distanceTo(at) <= radius) send(p, new CinemaPayload(CinemaPayload.FLASH, 1, ticks, argb));
		}
	}

	/** Black cinema bars for {@code ticks}. */
	public static void bars(ServerLevel level, Vec3 at, double radius, int ticks) {
		for (ServerPlayer p : level.players()) {
			if (p.position().distanceTo(at) <= radius) send(p, new CinemaPayload(CinemaPayload.BARS, 1, ticks, 0));
		}
	}

	private static void send(ServerPlayer player, CinemaPayload payload) {
		if (ServerPlayNetworking.canSend(player, CinemaPayload.TYPE)) ServerPlayNetworking.send(player, payload);
	}
}
