package com.overworldreborn.block;

import java.util.List;

import com.mojang.serialization.MapCodec;
import com.overworldreborn.registry.ModItems;
import net.minecraft.ChatFormatting;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Holder;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.util.RandomSource;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.effect.MobEffect;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.ExperienceOrb;
import net.minecraft.world.entity.item.ItemEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.StateDefinition;
import net.minecraft.world.level.block.state.properties.BooleanProperty;
import net.minecraft.world.phys.BlockHitResult;

/** Ancient shrine found in stone circles and groves. Touch it for a random blessing; bring an offering
 * (gold, an emerald or a crystal shard) for a stronger one and a gift. It then sleeps and slowly wakes again. */
public class ShrineBlock extends Block {
	public static final MapCodec<ShrineBlock> CODEC = simpleCodec(ShrineBlock::new);
	public static final BooleanProperty CHARGED = BooleanProperty.create("charged");

	private record Blessing(Holder<MobEffect> effect, int seconds, int amp, String key) {
	}

	private static final List<Blessing> BLESSINGS = List.of(
			new Blessing(MobEffects.REGENERATION, 30, 1, "regen"), new Blessing(MobEffects.SPEED, 180, 1, "speed"),
			new Blessing(MobEffects.STRENGTH, 180, 0, "strength"), new Blessing(MobEffects.LUCK, 600, 1, "luck"),
			new Blessing(MobEffects.HASTE, 180, 1, "haste"), new Blessing(MobEffects.NIGHT_VISION, 600, 0, "sight"),
			new Blessing(MobEffects.ABSORPTION, 180, 2, "shield"), new Blessing(MobEffects.JUMP_BOOST, 180, 1, "leap"),
			new Blessing(MobEffects.RESISTANCE, 120, 0, "stone"));

	public ShrineBlock(Properties properties) {
		super(properties);
		this.registerDefaultState(this.defaultBlockState().setValue(CHARGED, true));
	}

	@Override
	protected MapCodec<? extends Block> codec() {
		return CODEC;
	}

	@Override
	protected void createBlockStateDefinition(StateDefinition.Builder<Block, BlockState> builder) {
		builder.add(CHARGED);
	}

	public static int light(BlockState state) {
		return state.getValue(CHARGED) ? 11 : 2;
	}

	@Override
	protected InteractionResult useItemOn(ItemStack stack, BlockState state, Level level, BlockPos pos, Player player, InteractionHand hand, BlockHitResult hit) {
		boolean offering = stack.is(Items.GOLD_INGOT) || stack.is(Items.EMERALD) || stack.is(ModItems.CRYSTAL_SHARD);
		if (!offering || !state.getValue(CHARGED)) return InteractionResult.TRY_WITH_EMPTY_HAND;
		if (level instanceof ServerLevel server) {
			if (!player.getAbilities().instabuild) stack.shrink(1);
			this.bless(server, pos, state, player, true);
		}
		return InteractionResult.SUCCESS;
	}

	@Override
	protected InteractionResult useWithoutItem(BlockState state, Level level, BlockPos pos, Player player, BlockHitResult hit) {
		if (!state.getValue(CHARGED)) {
			if (!level.isClientSide()) {
				player.displayClientMessage(Component.translatable("block.overworld_reborn.ancient_shrine.sleeping").withStyle(ChatFormatting.GRAY), true);
			}
			return InteractionResult.SUCCESS;
		}
		if (level instanceof ServerLevel server) this.bless(server, pos, state, player, false);
		return InteractionResult.SUCCESS;
	}

	private void bless(ServerLevel level, BlockPos pos, BlockState state, Player player, boolean offering) {
		RandomSource r = level.getRandom();
		Blessing b = BLESSINGS.get(r.nextInt(BLESSINGS.size()));
		player.addEffect(new MobEffectInstance(b.effect(), b.seconds() * 20 * (offering ? 2 : 1), b.amp() + (offering ? 1 : 0)));
		player.displayClientMessage(Component.translatable("block.overworld_reborn.ancient_shrine." + b.key()).withStyle(ChatFormatting.AQUA), true);
		if (offering) {
			ItemStack gift = switch (r.nextInt(5)) {
				case 0 -> new ItemStack(ModItems.CRYSTAL_SHARD, 2 + r.nextInt(3));
				case 1 -> new ItemStack(Items.GOLDEN_APPLE);
				case 2 -> new ItemStack(Items.EMERALD, 2 + r.nextInt(3));
				case 3 -> new ItemStack(Items.EXPERIENCE_BOTTLE, 3);
				default -> new ItemStack(Items.AMETHYST_SHARD, 4);
			};
			level.addFreshEntity(new ItemEntity(level, pos.getX() + 0.5, pos.getY() + 1.2, pos.getZ() + 0.5, gift));
			level.addFreshEntity(new ExperienceOrb(level, pos.getX() + 0.5, pos.getY() + 1.2, pos.getZ() + 0.5, 15));
		}
		level.setBlockAndUpdate(pos, state.setValue(CHARGED, false));
		level.sendParticles(ParticleTypes.END_ROD, pos.getX() + 0.5, pos.getY() + 1.1, pos.getZ() + 0.5, 30, 0.3, 0.6, 0.3, 0.05);
		level.sendParticles(ParticleTypes.ENCHANT, pos.getX() + 0.5, pos.getY() + 1.5, pos.getZ() + 0.5, 40, 0.6, 0.6, 0.6, 0.6);
		level.playSound(null, pos, SoundEvents.BEACON_POWER_SELECT, SoundSource.BLOCKS, 1.0f, 1.4f);
		level.playSound(null, pos, SoundEvents.AMETHYST_BLOCK_RESONATE, SoundSource.BLOCKS, 1.0f, 0.8f);
	}

	@Override
	protected boolean isRandomlyTicking(BlockState state) {
		return !state.getValue(CHARGED);
	}

	@Override
	protected void randomTick(BlockState state, ServerLevel level, BlockPos pos, RandomSource random) {
		if (random.nextInt(6) == 0) {
			level.setBlockAndUpdate(pos, state.setValue(CHARGED, true));
			level.sendParticles(ParticleTypes.GLOW, pos.getX() + 0.5, pos.getY() + 1.1, pos.getZ() + 0.5, 12, 0.3, 0.3, 0.3, 0.02);
			level.playSound(null, pos, SoundEvents.AMETHYST_BLOCK_CHIME, SoundSource.BLOCKS, 1.0f, 1.2f);
		}
	}

	@Override
	public void animateTick(BlockState state, Level level, BlockPos pos, RandomSource random) {
		if (state.getValue(CHARGED) && random.nextInt(3) == 0) {
			level.addParticle(ParticleTypes.ENCHANT, pos.getX() + 0.5 + random.nextGaussian() * 0.6, pos.getY() + 1.4, pos.getZ() + 0.5 + random.nextGaussian() * 0.6, 0, -0.4, 0);
		}
	}
}
