package com.overworldreborn.client;

import java.io.InputStream;
import java.io.InputStreamReader;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import net.minecraft.client.model.geom.PartPose;
import net.minecraft.client.model.geom.builders.CubeDeformation;
import net.minecraft.client.model.geom.builders.CubeListBuilder;
import net.minecraft.client.model.geom.builders.LayerDefinition;
import net.minecraft.client.model.geom.builders.MeshDefinition;
import net.minecraft.client.model.geom.builders.PartDefinition;

/** Entity model description loaded from assets/overworld_reborn/reborn_models/&lt;name&gt;.json. */
public final class ModelSpec {
	public record Cube(int u, int v, float x, float y, float z, float w, float h, float d, float inflate, boolean mirror) {
	}

	public record Anim(String type, float phase, float amp, float speed, String axis, float side, int action, float rx, float ry, float rz) {
	}

	public record Part(String name, String parent, float px, float py, float pz, float rx, float ry, float rz, List<Cube> cubes, List<Anim> anims) {
	}

	private static final Map<String, ModelSpec> CACHE = new HashMap<>();

	public final int texWidth;
	public final int texHeight;
	public final List<Part> parts;

	private ModelSpec(int texWidth, int texHeight, List<Part> parts) {
		this.texWidth = texWidth;
		this.texHeight = texHeight;
		this.parts = parts;
	}

	private static float f(JsonArray a, int i) {
		return a.get(i).getAsFloat();
	}

	private static String str(JsonObject o, String key, String fallback) {
		return o.has(key) && !o.get(key).isJsonNull() ? o.get(key).getAsString() : fallback;
	}

	private static float num(JsonObject o, String key, float fallback) {
		return o.has(key) && !o.get(key).isJsonNull() ? o.get(key).getAsFloat() : fallback;
	}

	public static synchronized ModelSpec get(String name) {
		return CACHE.computeIfAbsent(name, ModelSpec::load);
	}

	private static ModelSpec load(String name) {
		String path = "/assets/overworld_reborn/reborn_models/" + name + ".json";
		try (InputStream in = ModelSpec.class.getResourceAsStream(path)) {
			if (in == null) throw new IllegalStateException("Missing model spec " + path);
			JsonObject root = JsonParser.parseReader(new InputStreamReader(in, StandardCharsets.UTF_8)).getAsJsonObject();
			JsonArray tex = root.getAsJsonArray("tex");
			List<Part> parts = new ArrayList<>();
			for (JsonElement pe : root.getAsJsonArray("parts")) {
				JsonObject p = pe.getAsJsonObject();
				JsonArray pivot = p.getAsJsonArray("pivot");
				JsonArray rot = p.getAsJsonArray("rot");
				List<Cube> cubes = new ArrayList<>();
				for (JsonElement ce : p.getAsJsonArray("cubes")) {
					JsonObject c = ce.getAsJsonObject();
					JsonArray uv = c.getAsJsonArray("uv");
					JsonArray from = c.getAsJsonArray("from");
					JsonArray size = c.getAsJsonArray("size");
					cubes.add(new Cube(uv.get(0).getAsInt(), uv.get(1).getAsInt(), f(from, 0), f(from, 1), f(from, 2),
							f(size, 0), f(size, 1), f(size, 2), num(c, "inflate", 0f), c.has("mirror") && c.get("mirror").getAsBoolean()));
				}
				List<Anim> anims = new ArrayList<>();
				for (JsonElement ae : p.getAsJsonArray("anim")) {
					JsonObject a = ae.getAsJsonObject();
					anims.add(new Anim(str(a, "t", ""), num(a, "phase", 0f), num(a, "amp", 1f), num(a, "speed", 0.1f),
							str(a, "axis", "x"), num(a, "side", 1f), (int) num(a, "action", 0f), num(a, "rx", 0f), num(a, "ry", 0f), num(a, "rz", 0f)));
				}
				parts.add(new Part(p.get("name").getAsString(), str(p, "parent", ""), f(pivot, 0), f(pivot, 1), f(pivot, 2),
						f(rot, 0), f(rot, 1), f(rot, 2), cubes, anims));
			}
			return new ModelSpec(tex.get(0).getAsInt(), tex.get(1).getAsInt(), parts);
		} catch (Exception e) {
			throw new IllegalStateException("Cannot load model spec " + name, e);
		}
	}

	public LayerDefinition createLayer() {
		MeshDefinition mesh = new MeshDefinition();
		PartDefinition root = mesh.getRoot();
		Map<String, PartDefinition> defs = new HashMap<>();
		for (Part p : this.parts) {
			PartDefinition parent = p.parent().isEmpty() ? root : defs.get(p.parent());
			CubeListBuilder builder = CubeListBuilder.create();
			for (Cube c : p.cubes()) {
				builder = builder.texOffs(c.u(), c.v()).mirror(c.mirror())
						.addBox(c.x(), c.y(), c.z(), c.w(), c.h(), c.d(), new CubeDeformation(c.inflate()));
			}
			PartDefinition def = parent.addOrReplaceChild(p.name(), builder, PartPose.offsetAndRotation(p.px(), p.py(), p.pz(), p.rx(), p.ry(), p.rz()));
			defs.put(p.name(), def);
		}
		return LayerDefinition.create(mesh, this.texWidth, this.texHeight);
	}
}
