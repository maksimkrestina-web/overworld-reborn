package com.overworldreborn.entity.fx;

import com.overworldreborn.OverworldReborn;
import net.minecraft.network.RegistryFriendlyByteBuf;
import net.minecraft.network.codec.ByteBufCodecs;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload;

/** One camera effect for one player: a shake, a screen flash or the letterbox bars of a cutscene. */
public record CinemaPayload(byte effect, float strength, int ticks, int color) implements CustomPacketPayload {
	public static final byte SHAKE = 0, FLASH = 1, BARS = 2;
	public static final CustomPacketPayload.Type<CinemaPayload> TYPE = new CustomPacketPayload.Type<>(OverworldReborn.id("cinema"));
	public static final StreamCodec<RegistryFriendlyByteBuf, CinemaPayload> CODEC = StreamCodec.composite(
			ByteBufCodecs.BYTE, CinemaPayload::effect,
			ByteBufCodecs.FLOAT, CinemaPayload::strength,
			ByteBufCodecs.VAR_INT, CinemaPayload::ticks,
			ByteBufCodecs.INT, CinemaPayload::color,
			CinemaPayload::new);

	@Override
	public CustomPacketPayload.Type<? extends CustomPacketPayload> type() {
		return TYPE;
	}
}
