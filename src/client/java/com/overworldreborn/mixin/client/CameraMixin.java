package com.overworldreborn.mixin.client;

import com.overworldreborn.client.fx.CinemaClient;
import net.minecraft.client.Camera;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.level.Level;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Shadow;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

/** Camera shake: turns the view a little after the camera has been placed for this frame. */
@Mixin(Camera.class)
public abstract class CameraMixin {
	@Shadow
	private float xRot;
	@Shadow
	private float yRot;

	@Shadow
	protected abstract void setRotation(float yRot, float xRot);

	@Inject(method = "setup", at = @At("TAIL"))
	private void overworldReborn$shake(Level level, Entity entity, boolean detached, boolean mirrored, float partialTick, CallbackInfo ci) {
		float yaw = CinemaClient.shakeYaw(partialTick), pitch = CinemaClient.shakePitch(partialTick);
		if (yaw != 0 || pitch != 0) this.setRotation(this.yRot + yaw, this.xRot + pitch);
	}
}
