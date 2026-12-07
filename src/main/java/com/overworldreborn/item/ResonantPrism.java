package com.overworldreborn.item;

import com.overworldreborn.entity.Abilities;
import com.overworldreborn.entity.Colossus;
import com.overworldreborn.registry.ModEntities;
import net.minecraft.ChatFormatting;
import net.minecraft.core.BlockPos;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.entity.EntitySpawnReason;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.context.UseOnContext;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.phys.AABB;

/** Made from the four dungeon seals. Used on the lodestone altar of the crystal arena, it awakens the Colossus. */
public class ResonantPrism extends Item {
	public ResonantPrism(Properties properties) {
		super(properties);
	}

	@Override
	public InteractionResult useOn(UseOnContext context) {
		BlockPos pos = context.getClickedPos();
		Player player = context.getPlayer();
		if (!context.getLevel().getBlockState(pos).is(Blocks.LODESTONE)) {
			if (player != null && !context.getLevel().isClientSide()) {
				player.displayClientMessage(Component.translatable("item.overworld_reborn.resonant_prism.need_altar").withStyle(ChatFormatting.GRAY), true);
			}
			return InteractionResult.PASS;
		}
		if (!(context.getLevel() instanceof ServerLevel level)) return InteractionResult.SUCCESS;
		if (!level.getEntitiesOfClass(Colossus.class, new AABB(pos).inflate(48)).isEmpty()) {
			if (player != null) player.displayClientMessage(Component.translatable("item.overworld_reborn.resonant_prism.already").withStyle(ChatFormatting.RED), true);
			return InteractionResult.FAIL;
		}
		Colossus boss = ModEntities.AMETHYST_COLOSSUS.create(level, EntitySpawnReason.TRIGGERED);
		if (boss == null) return InteractionResult.FAIL;
		boss.setPos(pos.getX() + 0.5, pos.getY() + 1, pos.getZ() + 0.5);
		level.addFreshEntity(boss);
		for (int i = 0; i < 4; i++) {
			var bolt = EntityType.LIGHTNING_BOLT.create(level, EntitySpawnReason.TRIGGERED);
			if (bolt != null) {
				double a = i * Math.PI / 2 + Math.PI / 4;
				bolt.setPos(pos.getX() + 0.5 + Math.cos(a) * 6, pos.getY() + 1, pos.getZ() + 0.5 + Math.sin(a) * 6);
				bolt.setVisualOnly(true);
				level.addFreshEntity(bolt);
			}
		}
		Abilities.fx(level, ParticleTypes.END_ROD, pos.getX() + 0.5, pos.getY() + 3, pos.getZ() + 0.5, 200, 1.5, 3, 1.5, 0.25);
		Abilities.fx(level, ParticleTypes.REVERSE_PORTAL, pos.getX() + 0.5, pos.getY() + 2, pos.getZ() + 0.5, 150, 2, 2, 2, 0.15);
		level.playSound(null, pos, SoundEvents.BEACON_ACTIVATE, SoundSource.HOSTILE, 4.0f, 0.5f);
		level.playSound(null, pos, SoundEvents.AMETHYST_BLOCK_RESONATE, SoundSource.HOSTILE, 4.0f, 0.4f);
		if (player != null && !player.getAbilities().instabuild) context.getItemInHand().shrink(1);
		return InteractionResult.SUCCESS;
	}
}
