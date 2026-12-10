package com.overworldreborn.client.lexicon;

import java.io.Reader;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.Optional;

import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import com.overworldreborn.OverworldReborn;
import net.minecraft.client.Minecraft;
import net.minecraft.server.packs.resources.Resource;

/** Contents of the Lexicon, read from assets/overworld_reborn/lexicon/&lt;language&gt;.json. */
public record LexiconData(String title, String welcome, Map<String, String> ui, List<Category> categories) {
	public record Category(String id, String name, String icon, String desc, List<Entry> entries) {
	}

	public record Entry(String id, String name, String icon, List<JsonObject> pages) {
	}

	public String ui(String key) {
		return this.ui.getOrDefault(key, key);
	}

	public static LexiconData load() {
		String code = Minecraft.getInstance().getLanguageManager().getSelected();
		String fallback = code.startsWith("ru") || code.startsWith("uk") || code.startsWith("be") ? "ru_ru" : "en_us";
		for (String candidate : new String[] {code, fallback}) {
			Optional<Resource> resource = Minecraft.getInstance().getResourceManager()
					.getResource(OverworldReborn.id("lexicon/" + candidate + ".json"));
			if (resource.isEmpty()) continue;
			try (Reader reader = resource.get().openAsReader()) {
				return parse(JsonParser.parseReader(reader).getAsJsonObject());
			} catch (Exception e) {
				OverworldReborn.LOGGER.error("Could not read the lexicon ({})", candidate, e);
			}
		}
		return new LexiconData("Lexicon", "", Map.of(), List.of());
	}

	private static LexiconData parse(JsonObject root) {
		Map<String, String> ui = new HashMap<>();
		for (Map.Entry<String, JsonElement> e : root.getAsJsonObject("ui").entrySet()) {
			ui.put(e.getKey(), e.getValue().getAsString());
		}
		List<Category> categories = new ArrayList<>();
		for (JsonElement c : root.getAsJsonArray("categories")) {
			JsonObject cat = c.getAsJsonObject();
			List<Entry> entries = new ArrayList<>();
			for (JsonElement el : cat.getAsJsonArray("entries")) {
				JsonObject entry = el.getAsJsonObject();
				List<JsonObject> pages = new ArrayList<>();
				for (JsonElement p : entry.getAsJsonArray("pages")) pages.add(p.getAsJsonObject());
				entries.add(new Entry(str(entry, "id"), str(entry, "name"), str(entry, "icon"), pages));
			}
			categories.add(new Category(str(cat, "id"), str(cat, "name"), str(cat, "icon"), str(cat, "desc"), entries));
		}
		return new LexiconData(str(root, "title"), str(root, "welcome"), ui, categories);
	}

	static String str(JsonObject o, String key) {
		return o.has(key) ? o.get(key).getAsString() : "";
	}
}
