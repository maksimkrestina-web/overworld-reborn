package com.overworldreborn.block;

import com.mojang.serialization.MapCodec;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.world.level.BlockGetter;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.VegetationBlock;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.phys.shapes.CollisionContext;
import net.minecraft.world.phys.shapes.VoxelShape;

/** Small biome plant that grows on any solid top face (calcite, basalt, snow, moss...). */
public class ModPlant extends VegetationBlock {
	public static final MapCodec<ModPlant> CODEC = simpleCodec(ModPlant::new);
	private static final VoxelShape SHAPE = Block.box(3, 0, 3, 13, 13, 13);

	public ModPlant(Properties properties) {
		super(properties);
	}

	@Override
	protected MapCodec<? extends VegetationBlock> codec() {
		return CODEC;
	}

	@Override
	protected VoxelShape getShape(BlockState state, BlockGetter level, BlockPos pos, CollisionContext context) {
		return SHAPE;
	}

	/** Pluck the plant: each biome plant gives something small and a short effect. */
	@Override
	protected net.minecraft.world.InteractionResult useWithoutItem(BlockState state, net.minecraft.world.level.Level level, BlockPos pos,
			net.minecraft.world.entity.player.Player player, net.minecraft.world.phys.BlockHitResult hit) {
		if (!(level instanceof net.minecraft.server.level.ServerLevel server)) return net.minecraft.world.InteractionResult.SUCCESS;
		String id = net.minecraft.core.registries.BuiltInRegistries.BLOCK.getKey(this).getPath();
		net.minecraft.world.item.ItemStack gift = net.minecraft.world.item.ItemStack.EMPTY;
		switch (id) {
			case "crystal_sprout" -> {
				gift = new net.minecraft.world.item.ItemStack(com.overworldreborn.registry.ModItems.CRYSTAL_SHARD);
				server.playSound(null, pos, net.minecraft.sounds.SoundEvents.AMETHYST_CLUSTER_BREAK, net.minecraft.sounds.SoundSource.BLOCKS, 1.0f, 1.3f);
			}
			case "glow_cap" -> {
				player.addEffect(new net.minecraft.world.effect.MobEffectInstance(net.minecraft.world.effect.MobEffects.NIGHT_VISION, 20 * 90, 0));
				player.getFoodData().eat(2, 0.3f);
				server.playSound(null, pos, net.minecraft.sounds.SoundEvents.GENERIC_EAT.value(), net.minecraft.sounds.SoundSource.PLAYERS, 1.0f, 1.2f);
			}
			case "ember_bloom" -> {
				player.addEffect(new net.minecraft.world.effect.MobEffectInstance(net.minecraft.world.effect.MobEffects.FIRE_RESISTANCE, 20 * 45, 0));
				if (server.getRandom().nextInt(3) == 0) gift = new net.minecraft.world.item.ItemStack(net.minecraft.world.item.Items.BLAZE_POWDER);
				server.playSound(null, pos, net.minecraft.sounds.SoundEvents.FIRECHARGE_USE, net.minecraft.sounds.SoundSource.BLOCKS, 0.6f, 1.4f);
			}
			case "frost_lily" -> {
				player.addEffect(new net.minecraft.world.effect.MobEffectInstance(net.minecraft.world.effect.MobEffects.REGENERATION, 20 * 8, 0));
				player.clearFire();
				server.playSound(null, pos, net.minecraft.sounds.SoundEvents.AMETHYST_BLOCK_CHIME, net.minecraft.sounds.SoundSource.BLOCKS, 1.0f, 1.6f);
			}
			default -> {
				return net.minecraft.world.InteractionResult.PASS;
			}
		}
		if (!gift.isEmpty() && !player.getInventory().add(gift)) player.drop(gift, false);
		server.sendParticles(net.minecraft.core.particles.ParticleTypes.HAPPY_VILLAGER, pos.getX() + 0.5, pos.getY() + 0.5, pos.getZ() + 0.5, 8, 0.3, 0.3, 0.3, 0);
		server.removeBlock(pos, false);
		return net.minecraft.world.InteractionResult.SUCCESS;
	}

	@Override
	protected boolean mayPlaceOn(BlockState state, BlockGetter level, BlockPos pos) {
		return state.isFaceSturdy(level, pos, Direction.UP);
	}
}
