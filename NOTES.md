# Overworld Reborn mod — working notes
- MC 1.21.11, Fabric API 0.141.7+1.21.11, loader 0.17.3, GeckoLib 5.4.4, Loom 1.15.4, Gradle 9.2.1 (wrapper: ./gradlew build), Java 21, Mojang mappings
- 1.21.11 Mojang names: Identifier (not ResourceLocation), villager classes in net.minecraft.world.entity.npc.villager
- Renderers: EntityRenderers.register (transitive AW), EntityModelLayerRegistry.registerModelLayer
- Entities: FabricEntityType.Builder.createMob(factory, category, b -> b.defaultAttributes(..).spawnRestriction(..))
- Creature renderers: GeoMobRenderer (GeckoLib) for all mobs, ColossusRenderer for the boss, ShardRenderer for crystal shards. The old SpecRenderer/ModelSpec pipeline was removed.
