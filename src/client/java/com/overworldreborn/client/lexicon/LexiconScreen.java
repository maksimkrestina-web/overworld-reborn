package com.overworldreborn.client.lexicon;

import static com.overworldreborn.client.lexicon.LexiconData.str;

import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.List;

import com.google.gson.JsonArray;
import com.google.gson.JsonObject;
import com.mojang.blaze3d.platform.InputConstants;
import com.overworldreborn.OverworldReborn;
import net.fabricmc.loader.api.FabricLoader;
import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.client.gui.screens.Screen;
import net.minecraft.client.input.KeyEvent;
import net.minecraft.client.input.MouseButtonEvent;
import net.minecraft.client.resources.sounds.SimpleSoundInstance;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.Identifier;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.util.FormattedCharSequence;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.item.alchemy.PotionContents;

/**
 * A two-page book in the spirit of Botania's Lexica: sections shown as icons, entry lists, flowing text,
 * crafting grids, bookmarks. It reopens where it was closed.
 */
public class LexiconScreen extends Screen {
	private static final int W = 272;
	private static final int H = 184;
	private static final int PAGE_W = 116;
	private static final int PAGE_H = 146;
	private static final int LINE = 9;
	private static final int ROWS = 7;
	private static final int ROW_H = 19;
	private static final int MAX_MARKS = 8;

	private static final int INK = 0xFF3A2A1A;
	private static final int FADED = 0xFF7A6A52;
	private static final int ACCENT = 0xFF5E2F96;
	private static final int PAPER = 0xFFF1E6C6;
	private static final int PAPER_SHADE = 0xFFD9C99F;
	private static final int COVER = 0xFF3A1D5E;
	private static final int COVER_EDGE = 0xFF1C0C30;
	private static final int GOLD = 0xFFE8BC45;

	// remembered between openings
	private static String openCategory;
	private static String openEntry;
	private static int openSpread;
	private static List<String> bookmarks;

	private record Hotspot(int x, int y, int w, int h, Runnable action) {
		boolean contains(double mx, double my) {
			return mx >= this.x && my >= this.y && mx < this.x + this.w && my < this.y + this.h;
		}
	}

	/** One physical page of an entry. */
	private record Leaf(String title, String icon, List<FormattedCharSequence> lines, List<String> shelf, JsonObject recipe) {
	}

	private final List<Hotspot> hotspots = new ArrayList<>();
	private LexiconData data;
	private List<Leaf> leaves = List.of();
	private int left;
	private int top;
	private int mouseX;
	private int mouseY;

	public LexiconScreen() {
		super(Component.translatable("item.overworld_reborn.lexicon"));
	}

	@Override
	protected void init() {
		this.data = LexiconData.load();
		if (bookmarks == null) bookmarks = loadBookmarks();
		this.left = (this.width - W) / 2;
		this.top = (this.height - H) / 2;
		this.relayout();
	}

	@Override
	public boolean isPauseScreen() {
		return false;
	}

	// ------------------------------------------------------------ navigation

	private LexiconData.Category category() {
		for (LexiconData.Category c : this.data.categories()) {
			if (c.id().equals(openCategory)) return c;
		}
		return null;
	}

	private LexiconData.Entry entry() {
		LexiconData.Category c = this.category();
		if (c == null) return null;
		for (LexiconData.Entry e : c.entries()) {
			if (e.id().equals(openEntry)) return e;
		}
		return null;
	}

	private void open(String category, String entry) {
		openCategory = category;
		openEntry = entry;
		openSpread = 0;
		this.relayout();
		this.pageSound();
	}

	private void back() {
		if (this.entry() != null) this.open(openCategory, null);
		else if (this.category() != null) this.open(null, null);
	}

	private int spreads() {
		if (this.entry() != null) return Math.max(1, (this.leaves.size() + 1) / 2);
		LexiconData.Category c = this.category();
		if (c != null) return Math.max(1, (c.entries().size() + ROWS - 1) / ROWS);
		return 1;
	}

	private void turn(int step) {
		int next = Math.max(0, Math.min(this.spreads() - 1, openSpread + step));
		if (next != openSpread) {
			openSpread = next;
			this.pageSound();
		}
	}

	private void pageSound() {
		this.minecraft.getSoundManager().play(SimpleSoundInstance.forUI(SoundEvents.BOOK_PAGE_TURN, 1.0f));
	}

	private void relayout() {
		LexiconData.Entry e = this.entry();
		this.leaves = e == null ? List.of() : this.paginate(e);
		openSpread = Math.max(0, Math.min(this.spreads() - 1, openSpread));
	}

	// ------------------------------------------------------------ layout

	private List<Leaf> paginate(LexiconData.Entry entry) {
		List<Leaf> out = new ArrayList<>();
		for (JsonObject page : entry.pages()) {
			// the very first page always carries the name of the entry
			String title = out.isEmpty() ? entry.name() : str(page, "title");
			String kind = str(page, "t");
			if (kind.equals("recipe")) {
				if (out.isEmpty()) title = entry.name();
				else title = this.stack(str(page, "result")).getHoverName().getString();
				out.add(new Leaf(title, "", List.of(), List.of(), page));
				continue;
			}
			String icon = str(page, "icon");
			List<String> shelf = new ArrayList<>();
			if (page.has("items")) {
				for (var item : page.getAsJsonArray("items")) shelf.add(item.getAsString());
			}
			String body = str(page, "text");
			List<FormattedCharSequence> lines = body.isEmpty() ? List.of() : this.font.split(Component.literal(body), PAGE_W);
			int used = this.headerHeight(title) + (icon.isEmpty() ? 0 : 26) + shelfHeight(shelf.size());
			int start = 0;
			do {
				int fit = Math.max(1, (PAGE_H - used) / LINE);
				int end = Math.min(lines.size(), start + fit);
				out.add(new Leaf(title, icon, new ArrayList<>(lines.subList(start, end)), shelf, null));
				start = end;
				title = "";
				icon = "";
				shelf = List.of();
				used = 0;
			} while (start < lines.size());
		}
		return out;
	}

	private int headerHeight(String title) {
		return title.isEmpty() ? 0 : this.font.split(Component.literal(title), PAGE_W).size() * LINE + 6;
	}

	private static int shelfHeight(int items) {
		return items == 0 ? 0 : ((items + 4) / 5) * 22 + 4;
	}

	private ItemStack stack(String id) {
		if (id.startsWith("potion:")) {
			return BuiltInRegistries.POTION.get(Identifier.parse(id.substring("potion:".length())))
					.map(potion -> PotionContents.createItemStack(Items.POTION, potion))
					.orElseGet(() -> new ItemStack(Items.POTION));
		}
		return new ItemStack(BuiltInRegistries.ITEM.getOptional(Identifier.parse(id)).orElse(Items.BARRIER));
	}

	// ------------------------------------------------------------ drawing

	@Override
	public void render(GuiGraphics g, int mx, int my, float partialTick) {
		super.render(g, mx, my, partialTick);
		this.mouseX = mx;
		this.mouseY = my;
		this.hotspots.clear();
		this.drawBook(g);
		int leftX = this.left + 13;
		int rightX = this.left + W - 13 - PAGE_W;
		int y = this.top + 12;
		LexiconData.Category c = this.category();
		if (this.entry() != null) {
			int first = openSpread * 2;
			if (first < this.leaves.size()) this.drawLeaf(g, this.leaves.get(first), leftX, y);
			if (first + 1 < this.leaves.size()) this.drawLeaf(g, this.leaves.get(first + 1), rightX, y);
			this.drawBookmarkFlag(g);
		} else if (c != null) {
			this.drawCategory(g, c, leftX, rightX, y);
		} else {
			this.drawHome(g, leftX, rightX, y);
		}
		this.drawFooter(g, leftX, rightX);
		this.drawBookmarkTabs(g);
	}

	private void drawBook(GuiGraphics g) {
		int x = this.left;
		int y = this.top;
		g.fill(x - 6, y - 5, x + W + 6, y + H + 5, COVER_EDGE);
		g.fill(x - 5, y - 4, x + W + 5, y + H + 4, COVER);
		// gold corners
		for (int cx : new int[] {x - 5, x + W - 5}) {
			for (int cy : new int[] {y - 4, y + H - 6}) {
				g.fill(cx, cy, cx + 10, cy + 10, GOLD);
				g.fill(cx + 3, cy + 3, cx + 7, cy + 7, COVER);
			}
		}
		g.fill(x + 3, y + 3, x + W - 3, y + H - 3, PAPER_SHADE);
		g.fill(x + 4, y + 4, x + W / 2 - 1, y + H - 5, PAPER);
		g.fill(x + W / 2 + 1, y + 4, x + W - 4, y + H - 5, PAPER);
		// spine shadow
		g.fill(x + W / 2 - 5, y + 4, x + W / 2 - 1, y + H - 5, 0x22503010);
		g.fill(x + W / 2 + 1, y + 4, x + W / 2 + 5, y + H - 5, 0x22503010);
		g.fill(x + W / 2 - 1, y + 3, x + W / 2 + 1, y + H - 3, COVER_EDGE);
	}

	/** Centred wrapped heading with a gold rule; returns the y below it. */
	private int drawTitle(GuiGraphics g, String title, int x, int y) {
		for (FormattedCharSequence line : this.font.split(Component.literal(title), PAGE_W)) {
			g.drawString(this.font, line, x + (PAGE_W - this.font.width(line)) / 2, y, ACCENT, false);
			y += LINE;
		}
		g.fill(x + 10, y + 1, x + PAGE_W - 10, y + 2, GOLD);
		return y + 6;
	}

	private int drawText(GuiGraphics g, List<FormattedCharSequence> lines, int x, int y) {
		for (FormattedCharSequence line : lines) {
			g.drawString(this.font, line, x, y, INK, false);
			y += LINE;
		}
		return y;
	}

	private void drawSlot(GuiGraphics g, String id, int x, int y, int count) {
		g.fill(x, y, x + 20, y + 20, PAPER_SHADE);
		g.fill(x + 1, y + 1, x + 19, y + 19, 0xFFE6D7AE);
		if (id.isEmpty()) return;
		ItemStack stack = this.stack(id);
		stack.setCount(count);
		g.renderItem(stack, x + 2, y + 2);
		g.renderItemDecorations(this.font, stack, x + 2, y + 2);
		if (this.hovering(x, y, 20, 20)) g.setTooltipForNextFrame(this.font, stack, this.mouseX, this.mouseY);
	}

	private boolean hovering(int x, int y, int w, int h) {
		return this.mouseX >= x && this.mouseY >= y && this.mouseX < x + w && this.mouseY < y + h;
	}

	private void drawLeaf(GuiGraphics g, Leaf leaf, int x, int y) {
		if (!leaf.title().isEmpty()) y = this.drawTitle(g, leaf.title(), x, y);
		if (leaf.recipe() != null) {
			this.drawRecipe(g, leaf.recipe(), x, y);
			return;
		}
		if (!leaf.icon().isEmpty()) {
			this.drawSlot(g, leaf.icon(), x + PAGE_W / 2 - 10, y, 1);
			y += 26;
		}
		if (!leaf.shelf().isEmpty()) {
			int n = leaf.shelf().size();
			for (int i = 0; i < n; i++) {
				int inRow = Math.min(5, n - i / 5 * 5);
				int rowX = x + (PAGE_W - (inRow * 22 - 2)) / 2;
				this.drawSlot(g, leaf.shelf().get(i), rowX + i % 5 * 22, y + i / 5 * 22, 1);
			}
			y += shelfHeight(n);
		}
		this.drawText(g, leaf.lines(), x, y);
	}

	private void drawRecipe(GuiGraphics g, JsonObject recipe, int x, int y) {
		JsonArray grid = recipe.getAsJsonArray("grid");
		int gx = x + PAGE_W / 2 - 31;
		for (int i = 0; i < 9; i++) {
			this.drawSlot(g, grid.get(i).getAsString(), gx + i % 3 * 21, y + i / 3 * 21, 1);
		}
		int mid = x + PAGE_W / 2;
		int ay = y + 66;
		g.fill(mid - 1, ay, mid + 1, ay + 6, ACCENT);
		g.fill(mid - 4, ay + 4, mid + 4, ay + 6, ACCENT);
		g.fill(mid - 2, ay + 6, mid + 2, ay + 8, ACCENT);
		this.drawSlot(g, str(recipe, "result"), mid - 10, ay + 11, recipe.get("count").getAsInt());
	}

	private void drawHome(GuiGraphics g, int leftX, int rightX, int y) {
		int ly = this.drawTitle(g, this.data.title(), leftX, y + 6);
		this.drawSlot(g, "overworld_reborn:lexicon", leftX + PAGE_W / 2 - 10, ly + 2, 1);
		this.drawText(g, this.font.split(Component.literal(this.data.welcome()), PAGE_W), leftX, ly + 30);

		int ry = this.drawTitle(g, this.data.ui("home"), rightX, y);
		LexiconData.Category hovered = null;
		List<LexiconData.Category> categories = this.data.categories();
		for (int i = 0; i < categories.size(); i++) {
			LexiconData.Category c = categories.get(i);
			int x = rightX + 5 + i % 4 * 27;
			int cy = ry + i / 4 * 27;
			boolean hover = this.hovering(x, cy, 25, 25);
			g.fill(x, cy, x + 25, cy + 25, hover ? GOLD : PAPER_SHADE);
			g.fill(x + 1, cy + 1, x + 24, cy + 24, hover ? 0xFFFFF4D2 : PAPER);
			g.renderItem(this.stack(c.icon()), x + 4, cy + 4);
			this.hotspots.add(new Hotspot(x, cy, 25, 25, () -> this.open(c.id(), null)));
			if (hover) hovered = c;
		}
		if (hovered != null) {
			int ny = ry + (categories.size() + 3) / 4 * 27 + 3;
			for (FormattedCharSequence line : this.font.split(Component.literal(hovered.name()), PAGE_W)) {
				g.drawString(this.font, line, rightX + (PAGE_W - this.font.width(line)) / 2, ny, ACCENT, false);
				ny += LINE;
			}
		}
	}

	private void drawCategory(GuiGraphics g, LexiconData.Category c, int leftX, int rightX, int y) {
		int ly = this.drawTitle(g, c.name(), leftX, y);
		this.drawSlot(g, c.icon(), leftX + PAGE_W / 2 - 10, ly, 1);
		this.drawText(g, this.font.split(Component.literal(c.desc()), PAGE_W), leftX, ly + 28);

		int first = openSpread * ROWS;
		for (int i = first; i < Math.min(c.entries().size(), first + ROWS); i++) {
			LexiconData.Entry e = c.entries().get(i);
			int ry = y + (i - first) * ROW_H;
			boolean hover = this.hovering(rightX - 2, ry, PAGE_W + 4, ROW_H);
			if (hover) g.fill(rightX - 2, ry, rightX + PAGE_W + 2, ry + ROW_H - 1, 0x33805AC0);
			g.renderItem(this.stack(e.icon()), rightX, ry + 1);
			List<FormattedCharSequence> name = this.font.split(Component.literal(e.name()), PAGE_W - 20);
			int rows = Math.min(2, name.size());
			int ny = ry + (rows == 1 ? 5 : 1);
			for (int k = 0; k < rows; k++) {
				g.drawString(this.font, name.get(k), rightX + 20, ny + k * LINE, hover ? ACCENT : INK, false);
			}
			this.hotspots.add(new Hotspot(rightX - 2, ry, PAGE_W + 4, ROW_H, () -> this.open(c.id(), e.id())));
		}
	}

	private void drawFooter(GuiGraphics g, int leftX, int rightX) {
		int y = this.top + H - 18;
		if (openSpread > 0) this.drawArrow(g, leftX, y, false);
		if (openSpread < this.spreads() - 1) this.drawArrow(g, rightX + PAGE_W - 18, y, true);
		if (this.spreads() > 1) {
			String number = (openSpread + 1) + "/" + this.spreads();
			g.drawString(this.font, number, rightX + (PAGE_W - this.font.width(number)) / 2, y + 2, FADED, false);
		}
		if (this.category() != null) {
			String label = this.data.ui("back");
			int w = this.font.width(label) + 12;
			int x = this.left + W / 2 - w / 2;
			int by = this.top + H - 4;
			boolean hover = this.hovering(x, by, w, 14);
			g.fill(x - 1, by - 1, x + w + 1, by + 15, COVER_EDGE);
			g.fill(x, by, x + w, by + 14, hover ? 0xFF7D45BD : COVER);
			g.drawString(this.font, label, x + 6, by + 3, hover ? 0xFFFFFFFF : GOLD, false);
			this.hotspots.add(new Hotspot(x, by, w, 14, this::back));
		}
	}

	private void drawArrow(GuiGraphics g, int x, int y, boolean forward) {
		boolean hover = this.hovering(x, y, 18, 12);
		int color = hover ? ACCENT : FADED;
		for (int i = 0; i < 6; i++) {
			int cx = forward ? x + 12 + i : x + 5 - i;
			g.fill(cx, y + 1 + (5 - i), cx + 1, y + 11 - (5 - i), color);
		}
		g.fill(forward ? x + 2 : x + 6, y + 4, forward ? x + 12 : x + 16, y + 8, color);
		this.hotspots.add(new Hotspot(x, y, 18, 12, () -> this.turn(forward ? 1 : -1)));
		if (hover) {
			g.setComponentTooltipForNextFrame(this.font, List.of(Component.literal(this.data.ui(forward ? "next" : "prev"))), this.mouseX, this.mouseY);
		}
	}

	private void drawBookmarkFlag(GuiGraphics g) {
		String key = openCategory + "/" + openEntry;
		boolean marked = bookmarks.contains(key);
		int x = this.left + W - 18;
		int y = this.top - 5;
		int color = marked ? 0xFFC8402F : 0xFF8C7C5C;
		g.fill(x, y, x + 9, y + 13, color);
		g.fill(x, y + 13, x + 3, y + 16, color);
		g.fill(x + 6, y + 13, x + 9, y + 16, color);
		this.hotspots.add(new Hotspot(x - 2, y, 13, 16, () -> {
			if (!bookmarks.remove(key) && bookmarks.size() < MAX_MARKS) bookmarks.add(key);
			saveBookmarks();
		}));
		if (this.hovering(x - 2, y, 13, 16)) {
			g.setComponentTooltipForNextFrame(this.font, List.of(Component.literal(this.data.ui(marked ? "unmark" : "mark"))), this.mouseX, this.mouseY);
		}
	}

	private void drawBookmarkTabs(GuiGraphics g) {
		int i = 0;
		for (String key : bookmarks) {
			String[] parts = key.split("/", 2);
			for (LexiconData.Category c : this.data.categories()) {
				if (!c.id().equals(parts[0])) continue;
				for (LexiconData.Entry e : c.entries()) {
					if (parts.length < 2 || !e.id().equals(parts[1])) continue;
					int x = this.left + W + 5;
					int y = this.top + 14 + i * 19;
					boolean hover = this.hovering(x, y, 18, 18);
					g.fill(x, y, x + 18, y + 18, hover ? GOLD : COVER_EDGE);
					g.fill(x, y + 1, x + 17, y + 17, PAPER);
					g.renderItem(this.stack(e.icon()), x, y + 1);
					this.hotspots.add(new Hotspot(x, y, 18, 18, () -> this.open(c.id(), e.id())));
					if (hover) g.setComponentTooltipForNextFrame(this.font, List.of(Component.literal(e.name())), this.mouseX, this.mouseY);
					i++;
				}
			}
		}
	}

	// ------------------------------------------------------------ input

	@Override
	public boolean mouseClicked(MouseButtonEvent event, boolean doubleClick) {
		if (event.button() == InputConstants.MOUSE_BUTTON_RIGHT) {
			this.back();
			return true;
		}
		for (Hotspot spot : this.hotspots) {
			if (spot.contains(event.x(), event.y())) {
				spot.action().run();
				return true;
			}
		}
		return super.mouseClicked(event, doubleClick);
	}

	@Override
	public boolean mouseScrolled(double mx, double my, double scrollX, double scrollY) {
		if (scrollY != 0) {
			this.turn(scrollY < 0 ? 1 : -1);
			return true;
		}
		return super.mouseScrolled(mx, my, scrollX, scrollY);
	}

	@Override
	public boolean keyPressed(KeyEvent event) {
		if (event.key() == InputConstants.KEY_BACKSPACE) {
			this.back();
			return true;
		}
		if (event.key() == InputConstants.KEY_LEFT) {
			this.turn(-1);
			return true;
		}
		if (event.key() == InputConstants.KEY_RIGHT) {
			this.turn(1);
			return true;
		}
		return super.keyPressed(event);
	}

	// ------------------------------------------------------------ bookmarks on disk

	private static Path bookmarkFile() {
		return FabricLoader.getInstance().getConfigDir().resolve("overworld_reborn_lexicon.txt");
	}

	private static List<String> loadBookmarks() {
		try {
			if (Files.exists(bookmarkFile())) return new ArrayList<>(Files.readAllLines(bookmarkFile()));
		} catch (IOException e) {
			OverworldReborn.LOGGER.warn("Could not read lexicon bookmarks", e);
		}
		return new ArrayList<>();
	}

	private static void saveBookmarks() {
		try {
			Files.write(bookmarkFile(), bookmarks);
		} catch (IOException e) {
			OverworldReborn.LOGGER.warn("Could not save lexicon bookmarks", e);
		}
	}
}
