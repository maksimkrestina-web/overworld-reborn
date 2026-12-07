package com.overworldreborn.client;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

import net.minecraft.client.model.EntityModel;
import net.minecraft.client.model.geom.ModelPart;
import net.minecraft.util.Mth;

/** Generic animated model built from a {@link ModelSpec}. Animations are chosen per part in the spec. */
public class SpecModel extends EntityModel<SpecRenderState> {
	private static final float DEG = (float) (Math.PI / 180.0);
	private static final float PI = (float) Math.PI;

	private record Entry(ModelPart part, ModelSpec.Part spec) {
	}

	private final List<Entry> entries = new ArrayList<>();

	public SpecModel(ModelPart root, ModelSpec spec) {
		super(root);
		Map<String, ModelPart> parts = new HashMap<>();
		for (ModelSpec.Part p : spec.parts) {
			ModelPart parent = p.parent().isEmpty() ? root : parts.get(p.parent());
			ModelPart part = parent.getChild(p.name());
			parts.put(p.name(), part);
			this.entries.add(new Entry(part, p));
		}
	}

	@Override
	public void setupAnim(SpecRenderState s) {
		float walk = s.walkAnimationPos;
		float speed = Math.min(1.0f, s.walkAnimationSpeed);
		float age = s.ageInTicks;
		float attack = s.attackAnim;
		for (Entry e : this.entries) {
			ModelSpec.Part p = e.spec();
			float rx = p.rx();
			float ry = p.ry();
			float rz = p.rz();
			for (ModelSpec.Anim a : p.anims()) {
				switch (a.type()) {
					case "head" -> {
						ry += s.yRot * DEG;
						rx += s.xRot * DEG;
					}
					case "leg" -> rx += Mth.cos(walk * 0.6662f + a.phase() * PI) * 1.4f * speed * a.amp();
					case "arm" -> {
						rx += Mth.cos(walk * 0.6662f + a.phase() * PI) * 1.0f * speed * a.amp();
						rz += (a.phase() > 0.5f ? -1 : 1) * (Mth.cos(age * 0.09f) * 0.05f + 0.05f);
						if (attack > 0) rx -= Mth.sin(attack * PI) * 1.8f * a.amp();
						if (s.action == 1) rx -= 2.4f;
						else if (s.action == 2) rx -= 2.9f;
						else if (s.action == 4) {
							rx -= 1.2f;
							rz += (a.phase() > 0.5f ? -0.8f : 0.8f);
						}
					}
					case "sway" -> {
						float v = Mth.sin(age * a.speed() + a.phase()) * a.amp();
						switch (a.axis()) {
							case "y" -> ry += v;
							case "z" -> rz += v;
							default -> rx += v;
						}
					}
					case "tail" -> {
						ry += Mth.sin(age * 0.15f + walk * 0.5f) * 0.35f * a.amp();
						rx += Mth.cos(age * 0.1f) * 0.05f * a.amp();
					}
					case "spider" -> {
						float t = walk * 1.3324f + a.phase() * PI;
						ry += Mth.cos(t) * 0.45f * speed * a.amp();
						rz += Math.abs(Mth.sin(t)) * 0.4f * speed * a.amp() * a.side();
					}
					case "pose" -> {            // extra rotation while a given action (windup/cast) plays; action 9 = any
						if (s.action == a.action() || (a.action() == 9 && s.action != 0)) {
							rx += a.rx();
							ry += a.ry();
							rz += a.rz();
						}
					}
					case "swing" -> {           // melee swing
						float t = Mth.sin(attack * PI);
						rx += t * a.rx();
						ry += t * a.ry();
						rz += t * a.rz();
					}
					case "spin" -> {
						switch (a.axis()) {
							case "z" -> rz += age * a.speed();
							case "x" -> rx += age * a.speed();
							default -> ry += age * a.speed();
						}
					}
					case "flinch" -> {          // recoil when damaged
						rx += s.hurt * a.rx();
						rz += s.hurt * a.rz() * Mth.sin(age * 2.0f);
					}
					case "stride" -> {          // heavy body roll while walking
						rz += Mth.cos(walk * 0.6662f) * 0.06f * speed * a.amp();
						ry += Mth.sin(walk * 0.6662f) * 0.05f * speed * a.amp();
					}
					case "breathe" -> rx += Mth.sin(age * 0.07f + a.phase()) * 0.03f * a.amp();
					case "flap" -> rz += Mth.sin(age * a.speed() + a.phase()) * a.amp() * a.side();
					default -> {
					}
				}
			}
			ModelPart m = e.part();
			m.xRot = rx;
			m.yRot = ry;
			m.zRot = rz;
		}
	}
}
