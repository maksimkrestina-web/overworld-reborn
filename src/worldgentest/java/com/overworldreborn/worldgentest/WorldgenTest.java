package com.overworldreborn.worldgentest;

import net.fabricmc.api.ModInitializer;
import net.fabricmc.fabric.api.event.lifecycle.v1.ServerLifecycleEvents;
import net.fabricmc.fabric.api.event.lifecycle.v1.ServerTickEvents;
import net.minecraft.core.BlockPos;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.level.chunk.status.ChunkStatus;
import org.apache.logging.log4j.Level;
import org.apache.logging.log4j.LogManager;
import org.apache.logging.log4j.core.LogEvent;
import org.apache.logging.log4j.core.appender.AbstractAppender;
import org.apache.logging.log4j.core.config.Property;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

import java.io.IOException;
import java.io.PrintWriter;
import java.io.StringWriter;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.Collections;
import java.util.List;
import java.util.Map;
import java.util.TreeMap;
import java.util.concurrent.atomic.AtomicInteger;
import java.util.regex.Pattern;

/**
 * Dev-only worldgen smoke test (source set "worldgentest", never shipped in the mod jar).
 *
 * Runs inside a dedicated server started by `gradle runWorldgenTest`. After the server starts it
 * generates a grid of regions of chunks up to FULL status, spread far apart so that many biomes
 * and structures are hit. Every ERROR log line (and every WARN that carries an exception) from any
 * thread is collected, as is any exception thrown by chunk generation itself. At the end it writes
 * worldgen-test-result.txt into the run directory (first line PASS or FAIL) and stops the server.
 *
 * Tunable with -D system properties (see build.gradle):
 *   owr.worldgentest.regionsPerSide  regions along each axis (default 5, so 25 regions)
 *   owr.worldgentest.regionChunks    region side length in chunks (default 10, so 100 chunks each)
 *   owr.worldgentest.spacing         distance between region centres in blocks (default 4000)
 *   owr.worldgentest.maxMinutes      give up and fail after this long (default 15)
 *   owr.worldgentest.ignore          regexes, separated by "||", for log messages that should not fail the test
 */
public class WorldgenTest implements ModInitializer {
	private static final String LOGGER_NAME = "overworld_reborn_worldgentest";
	private static final Logger LOGGER = LoggerFactory.getLogger(LOGGER_NAME);
	private static final Path RESULT_FILE = Path.of("worldgen-test-result.txt");
	private static final int MAX_STORED_ERRORS = 50;
	/** Milliseconds of each server tick spent generating chunks. */
	private static final long TICK_BUDGET_MS = 40;

	private final int regionsPerSide = Integer.getInteger("owr.worldgentest.regionsPerSide", 5);
	private final int regionChunks = Integer.getInteger("owr.worldgentest.regionChunks", 10);
	private final int spacing = Integer.getInteger("owr.worldgentest.spacing", 4000);
	private final long maxMillis = Integer.getInteger("owr.worldgentest.maxMinutes", 15) * 60_000L;
	private final List<Pattern> ignored = new ArrayList<>();

	private final List<String> errors = Collections.synchronizedList(new ArrayList<>());
	private final AtomicInteger errorCount = new AtomicInteger();
	private final Map<String, Integer> biomes = new TreeMap<>();

	private int[] queueX;
	private int[] queueZ;
	private volatile int next;
	private boolean running;
	private volatile boolean finished;
	private long startedAt;

	@Override
	public void onInitialize() {
		String ignore = System.getProperty("owr.worldgentest.ignore", "");
		for (String regex : ignore.split("\\|\\|")) {
			if (!regex.isBlank()) ignored.add(Pattern.compile(regex));
		}
		installLogCapture();
		buildQueue();
		try {
			Files.deleteIfExists(RESULT_FILE);
		} catch (IOException e) {
			throw new RuntimeException(e);
		}

		ServerLifecycleEvents.SERVER_STARTED.register(server -> {
			LOGGER.info("[worldgen-test] server started, generating {} chunks in {} regions (seed {})",
					queueX.length, regionsPerSide * regionsPerSide, server.overworld().getSeed());
			startedAt = System.currentTimeMillis();
			running = true;
			startWallClockWatchdog();
		});
		ServerTickEvents.END_SERVER_TICK.register(this::tick);
		ServerLifecycleEvents.SERVER_STOPPING.register(server -> {
			if (!finished) {
				recordError("server stopped before the worldgen test finished (crash?)");
				finish(server, "aborted");
			}
		});
	}

	private void buildQueue() {
		int total = regionsPerSide * regionsPerSide * regionChunks * regionChunks;
		queueX = new int[total];
		queueZ = new int[total];
		int i = 0;
		int half = regionsPerSide / 2;
		for (int rx = 0; rx < regionsPerSide; rx++) {
			for (int rz = 0; rz < regionsPerSide; rz++) {
				int centreChunkX = ((rx - half) * spacing) >> 4;
				int centreChunkZ = ((rz - half) * spacing) >> 4;
				int start = -regionChunks / 2;
				for (int dx = 0; dx < regionChunks; dx++) {
					for (int dz = 0; dz < regionChunks; dz++) {
						queueX[i] = centreChunkX + start + dx;
						queueZ[i] = centreChunkZ + start + dz;
						i++;
					}
				}
			}
		}
	}

	private void tick(MinecraftServer server) {
		if (!running || finished) return;
		if (System.currentTimeMillis() - startedAt > maxMillis) {
			recordError("timed out after " + (maxMillis / 60_000) + " min with " + next + "/" + queueX.length + " chunks generated");
			finish(server, "timeout");
			return;
		}
		ServerLevel level = server.overworld();
		long deadline = System.nanoTime() + TICK_BUDGET_MS * 1_000_000L;
		while (next < queueX.length && System.nanoTime() < deadline) {
			int cx = queueX[next];
			int cz = queueZ[next];
			try {
				level.getChunk(cx, cz, ChunkStatus.FULL, true);
				String biome = level.getBiome(new BlockPos((cx << 4) + 8, 64, (cz << 4) + 8)).getRegisteredName();
				biomes.merge(biome, 1, Integer::sum);
			} catch (Throwable t) {
				recordError("chunk [" + cx + ", " + cz + "] failed to generate: " + stackTrace(t));
				finish(server, "exception");
				return;
			}
			next++;
			if (next % 250 == 0) {
				LOGGER.info("[worldgen-test] {}/{} chunks, {} s", next, queueX.length,
						(System.currentTimeMillis() - startedAt) / 1000);
			}
		}
		if (next >= queueX.length) finish(server, "done");
	}

	/**
	 * The tick-based timeout above only works while the server ticks. If the server thread hangs
	 * (deadlock, paused server, endless generation), this thread fails the test on wall-clock time.
	 */
	private void startWallClockWatchdog() {
		Thread watchdog = new Thread(() -> {
			try {
				Thread.sleep(maxMillis + 120_000);
			} catch (InterruptedException e) {
				return;
			}
			synchronized (this) {
				if (finished) return;
				finished = true;
			}
			String out = "FAIL\nreason: hang (server thread stopped making progress)\nchunks generated: "
					+ next + "/" + queueX.length + "\n";
			try {
				Files.writeString(RESULT_FILE, out, StandardCharsets.UTF_8);
			} catch (IOException ignored) {
			}
			LOGGER.info("[worldgen-test] FAIL: hang after {} chunks, killing the server", next);
			Runtime.getRuntime().halt(1);
		}, "worldgen-test-watchdog");
		watchdog.setDaemon(true);
		watchdog.start();
	}

	private void finish(MinecraftServer server, String reason) {
		synchronized (this) {
			if (finished) return;
			finished = true;
		}
		running = false;
		boolean pass = errorCount.get() == 0 && next >= queueX.length;
		long seconds = (System.currentTimeMillis() - startedAt) / 1000;

		StringBuilder out = new StringBuilder();
		out.append(pass ? "PASS" : "FAIL").append('\n');
		out.append("reason: ").append(reason).append('\n');
		out.append("seed: ").append(server.overworld().getSeed()).append('\n');
		out.append("chunks generated: ").append(next).append('/').append(queueX.length).append('\n');
		out.append("time: ").append(seconds).append(" s\n");
		out.append("errors: ").append(errorCount.get()).append('\n');
		synchronized (errors) {
			for (String e : errors) out.append("\n--- error ---\n").append(e).append('\n');
		}
		out.append("\n--- biomes at chunk centres, y=64 ---\n");
		biomes.forEach((b, n) -> out.append(n).append('\t').append(b).append('\n'));
		try {
			Files.writeString(RESULT_FILE, out.toString(), StandardCharsets.UTF_8);
		} catch (IOException e) {
			LOGGER.error("[worldgen-test] could not write {}", RESULT_FILE, e);
		}
		LOGGER.info("[worldgen-test] {}: {} chunks in {} s, {} errors, {} distinct biomes",
				pass ? "PASS" : "FAIL", next, seconds, errorCount.get(), biomes.size());

		server.halt(false);
		// Safety net in case the server hangs while shutting down.
		Thread killer = new Thread(() -> {
			try {
				Thread.sleep(180_000);
			} catch (InterruptedException ignored) {
				return;
			}
			Runtime.getRuntime().halt(pass ? 0 : 1);
		}, "worldgen-test-killer");
		killer.setDaemon(true);
		killer.start();
	}

	private void recordError(String message) {
		errorCount.incrementAndGet();
		if (errors.size() < MAX_STORED_ERRORS) errors.add(message);
	}

	private void installLogCapture() {
		AbstractAppender appender = new AbstractAppender("WorldgenTestCapture", null, null, true, Property.EMPTY_ARRAY) {
			@Override
			public void append(LogEvent event) {
				if (finished || LOGGER_NAME.equals(event.getLoggerName())) return;
				boolean isError = event.getLevel().isMoreSpecificThan(Level.ERROR);
				boolean warnWithException = event.getLevel().isMoreSpecificThan(Level.WARN) && event.getThrown() != null;
				if (!isError && !warnWithException) return;
				String message = event.getMessage().getFormattedMessage();
				for (Pattern p : ignored) {
					if (p.matcher(message).find()) return;
				}
				StringBuilder sb = new StringBuilder()
						.append('[').append(event.getLevel()).append("] [").append(event.getThreadName()).append("] ")
						.append(event.getLoggerName()).append(": ").append(message);
				if (event.getThrown() != null) sb.append('\n').append(stackTrace(event.getThrown()));
				recordError(sb.toString());
			}
		};
		appender.start();
		((org.apache.logging.log4j.core.Logger) LogManager.getRootLogger()).addAppender(appender);
	}

	private static String stackTrace(Throwable t) {
		StringWriter sw = new StringWriter();
		t.printStackTrace(new PrintWriter(sw));
		String s = sw.toString();
		return s.length() > 8000 ? s.substring(0, 8000) + "\n..." : s;
	}
}
