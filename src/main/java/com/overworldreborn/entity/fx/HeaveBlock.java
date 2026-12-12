package com.overworldreborn.entity.fx;

import net.minecraft.core.BlockPos;
import net.minecraft.network.protocol.game.ClientboundAddEntityPacket;
import net.minecraft.network.syncher.EntityDataAccessor;
import net.minecraft.network.syncher.EntityDataSerializers;
import net.minecraft.network.syncher.SynchedEntityData;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.item.FallingBlockEntity;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.RenderShape;
import net.minecraft.world.level.block.state.BlockState;

/**
 * A copy of a floor block that jumps up and drops back into place: rows of these make the ground heave in a wave.
 * The real block never moves. The copy sits one block higher than it looks (the renderer draws it one block lower)
 * so that it is lit like the floor's surface instead of like the inside of a block.
 */
public class HeaveBlock extends FallingBlockEntity {
	private static final EntityDataAccessor<Float> LIFT = SynchedEntityData.defineId(HeaveBlock.class, EntityDataSerializers.FLOAT);
	private static final EntityDataAccessor<Integer> DURATION = SynchedEntityData.defineId(HeaveBlock.class, EntityDataSerializers.INT);

	private BlockState shown = Blocks.STONE.defaultBlockState();
	private double baseY = Double.NaN;
	private int age;

	public HeaveBlock(EntityType<? extends HeaveBlock> type, Level level) {
		super(type, level);
		this.noPhysics = true;
		this.setNoGravity(true);
	}

	/** Pops the floor block at {@code floor} up by {@code lift} blocks over {@code duration} ticks. False if there is nothing to lift. */
	public static boolean pop(ServerLevel level, BlockPos floor, float lift, int duration) {
		BlockState state = level.getBlockState(floor);
		if (state.isAir() || state.getRenderShape() != RenderShape.MODEL || !state.isCollisionShapeFullBlock(level, floor)) return false;
		if (!level.getBlockState(floor.above()).getCollisionShape(level, floor.above()).isEmpty()) return false;
		HeaveBlock h = new HeaveBlock(FxTypes.HEAVE, level);
		h.shown = state;
		h.setPos(floor.getX() + 0.5, floor.getY() + 1, floor.getZ() + 0.5);
		h.baseY = h.getY();
		h.setStartPos(floor);
		h.entityData.set(LIFT, lift);
		h.entityData.set(DURATION, duration);
		return level.addFreshEntity(h);
	}

	@Override
	protected void defineSynchedData(SynchedEntityData.Builder builder) {
		super.defineSynchedData(builder);
		builder.define(LIFT, 0.5f);
		builder.define(DURATION, 10);
	}

	@Override
	public BlockState getBlockState() {
		return this.shown;
	}

	@Override
	public void recreateFromPacket(ClientboundAddEntityPacket packet) {
		super.recreateFromPacket(packet);
		this.shown = Block.stateById(packet.getData());
		this.baseY = packet.getY();
	}

	@Override
	public void tick() {
		this.age++;
		if (Double.isNaN(this.baseY)) this.baseY = this.getY();
		int duration = Math.max(2, this.entityData.get(DURATION));
		double f = this.age / (double) duration;
		if (f >= 1) {
			this.setPos(this.getX(), this.baseY, this.getZ());
			if (!this.level().isClientSide()) this.discard();
			return;
		}
		// quick rise, slower settle, a little bounce at the end
		double lift = this.entityData.get(LIFT);
		double y = f < 0.35 ? Math.sin(f / 0.35 * Math.PI / 2) : Math.cos((f - 0.35) / 0.65 * Math.PI / 2);
		if (f > 0.85) y -= Math.sin((f - 0.85) / 0.15 * Math.PI) * 0.08;
		this.setPos(this.getX(), this.baseY + lift * y, this.getZ());
	}

	@Override
	public boolean isPickable() {
		return false;
	}

	@Override
	public boolean isAttackable() {
		return false;
	}

	@Override
	public boolean canBeCollidedWith(Entity other) {
		return false;
	}

	@Override
	public boolean hurtServer(ServerLevel level, DamageSource source, float amount) {
		return false;
	}

	@Override
	public boolean shouldBeSaved() {
		return false;
	}
}
