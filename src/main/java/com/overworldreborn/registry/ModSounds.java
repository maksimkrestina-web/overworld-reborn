package com.overworldreborn.registry;

import com.overworldreborn.OverworldReborn;
import net.minecraft.core.Registry;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.resources.Identifier;
import net.minecraft.sounds.SoundEvent;

/** Custom sound events of the Colossus fight (defined in assets/overworld_reborn/sounds.json). */
public final class ModSounds {
	public static final SoundEvent BEAM_CHARGE = register("colossus.beam_charge");
	public static final SoundEvent BEAM_LOOP = register("colossus.beam_loop");
	public static final SoundEvent CRYSTAL_GROW = register("colossus.crystal_grow");
	public static final SoundEvent DASH = register("colossus.dash");
	public static final SoundEvent HURT = register("colossus.hurt");
	public static final SoundEvent ROAR = register("colossus.roar");
	public static final SoundEvent DEATH = register("colossus.death");
	public static final SoundEvent SHOOT = register("colossus.shoot");
	public static final SoundEvent STEP = register("colossus.step");
	public static final SoundEvent SLAM = register("colossus.slam");

	private static SoundEvent register(String name) {
		Identifier id = OverworldReborn.id(name);
		return Registry.register(BuiltInRegistries.SOUND_EVENT, id, SoundEvent.createVariableRangeEvent(id));
	}

	public static void init() {
	}
}
