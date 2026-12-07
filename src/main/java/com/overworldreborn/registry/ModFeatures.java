package com.overworldreborn.registry;

import java.util.ArrayList;
import java.util.List;

import com.overworldreborn.OverworldReborn;
import com.overworldreborn.entity.CrystalShard;
import net.fabricmc.fabric.api.entity.event.v1.ServerLivingEntityEvents;
import net.fabricmc.fabric.api.event.lifecycle.v1.ServerTickEvents;
import net.fabricmc.fabric.api.networking.v1.ServerPlayConnectionEvents;
import net.fabricmc.fabric.api.registry.FabricBrewingRecipeRegistryBuilder;
import net.minecraft.core.Holder;
import net.minecraft.core.Registry;
import net.minecraft.core.component.DataComponents;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.server.network.Filterable;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.item.alchemy.Potion;
import net.minecraft.world.item.alchemy.Potions;
import net.minecraft.world.item.component.WrittenBookContent;
import net.minecraft.world.phys.Vec3;

/** Gameplay glue: guide book, Colossus armour set bonus, custom potions. */
public final class ModFeatures {
	private ModFeatures() {
	}

	public static final int GUIDE_PAGES = 10;
	private static final String GUIDE_TAG = "overworld_reborn.got_guide";

	public static Holder<Potion> CRYSTAL_SKIN;
	public static Holder<Potion> LONG_CRYSTAL_SKIN;
	public static Holder<Potion> SALAMANDER;
	public static Holder<Potion> LONG_SALAMANDER;

	private static Holder<Potion> potion(String name, MobEffectInstance... effects) {
		return Registry.registerForHolder(BuiltInRegistries.POTION, OverworldReborn.id(name), new Potion(name, effects));
	}

	public static ItemStack guideBook() {
		ItemStack book = new ItemStack(Items.WRITTEN_BOOK);
		List<Filterable<Component>> pages = new ArrayList<>();
		for (int i = 1; i <= GUIDE_PAGES; i++) {
			pages.add(Filterable.passThrough(Component.translatable("guide.overworld_reborn.p" + i)));
		}
		book.set(DataComponents.WRITTEN_BOOK_CONTENT,
				new WrittenBookContent(Filterable.passThrough("Overworld Reborn"), "Overworld Reborn", 0, pages, true));
		return book;
	}

	public static boolean colossusSet(LivingEntity e) {
		return e.getItemBySlot(EquipmentSlot.HEAD).is(ModItems.COLOSSUS_HELMET)
				&& e.getItemBySlot(EquipmentSlot.CHEST).is(ModItems.COLOSSUS_CHESTPLATE)
				&& e.getItemBySlot(EquipmentSlot.LEGS).is(ModItems.COLOSSUS_LEGGINGS)
				&& e.getItemBySlot(EquipmentSlot.FEET).is(ModItems.COLOSSUS_BOOTS);
	}

	public static void init() {
		CRYSTAL_SKIN = potion("crystal_skin", new MobEffectInstance(MobEffects.RESISTANCE, 3600, 0));
		LONG_CRYSTAL_SKIN = potion("long_crystal_skin", new MobEffectInstance(MobEffects.RESISTANCE, 9600, 0));
		SALAMANDER = potion("salamander", new MobEffectInstance(MobEffects.FIRE_RESISTANCE, 3600, 0), new MobEffectInstance(MobEffects.STRENGTH, 1800, 0));
		LONG_SALAMANDER = potion("long_salamander", new MobEffectInstance(MobEffects.FIRE_RESISTANCE, 9600, 0), new MobEffectInstance(MobEffects.STRENGTH, 4800, 0));

		FabricBrewingRecipeRegistryBuilder.BUILD.register(builder -> {
			builder.addMix(Potions.AWKWARD, ModItems.CRYSTAL_SHARD, CRYSTAL_SKIN);
			builder.addMix(CRYSTAL_SKIN, Items.REDSTONE, LONG_CRYSTAL_SKIN);
			builder.addMix(Potions.AWKWARD, ModItems.SALAMANDER_SCALE, SALAMANDER);
			builder.addMix(SALAMANDER, Items.REDSTONE, LONG_SALAMANDER);
		});

		// first join: hand out the guide book once
		ServerPlayConnectionEvents.JOIN.register((handler, sender, server) -> {
			ServerPlayer p = handler.getPlayer();
			if (p.getTags().contains(GUIDE_TAG)) return;
			p.addTag(GUIDE_TAG);
			ItemStack book = guideBook();
			if (!p.getInventory().add(book)) p.drop(book, false);
		});

		// Colossus armour: full set grants resistance
		ServerTickEvents.END_SERVER_TICK.register(server -> {
			if (server.getTickCount() % 20 != 0) return;
			for (ServerPlayer p : server.getPlayerList().getPlayers()) {
				if (colossusSet(p)) p.addEffect(new MobEffectInstance(MobEffects.RESISTANCE, 50, 0, true, false, true));
			}
		});

		// ...and answers hits with a burst of homing crystal shards
		ServerLivingEntityEvents.AFTER_DAMAGE.register((entity, source, baseDamage, damage, blocked) -> {
			if (!(entity instanceof ServerPlayer p) || !(p.level() instanceof ServerLevel level)) return;
			if (!(source.getEntity() instanceof LivingEntity attacker) || attacker == p || !colossusSet(p)) return;
			if (p.getRandom().nextFloat() > 0.35f) return;
			Vec3 from = p.position().add(0, p.getBbHeight() + 0.4, 0);
			for (int i = 0; i < 3; i++) {
				double a = Math.PI * 2 * i / 3;
				CrystalShard.fire(level, p, from.add(Math.cos(a) * 0.6, 0, Math.sin(a) * 0.6), new Vec3(Math.cos(a), 0.5, Math.sin(a)), 0.6, 5.0f, attacker);
			}
			level.sendParticles(ParticleTypes.END_ROD, from.x, from.y, from.z, 12, 0.4, 0.3, 0.4, 0.05);
			level.playSound(null, p.getX(), p.getY(), p.getZ(), SoundEvents.AMETHYST_BLOCK_RESONATE, SoundSource.PLAYERS, 1.0f, 1.3f);
		});
	}
}
