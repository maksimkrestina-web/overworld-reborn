# Overworld Reborn mod — working notes
- MC 1.21.11, Fabric API 0.141.7+1.21.11, loader 0.17.3, Loom 1.13.3, Gradle 9.1.0, Mojang mappings
- 1.21.11 Mojang names: Identifier (not ResourceLocation), villager classes in net.minecraft.world.entity.npc.villager
- Renderers: EntityRenderers.register (transitive AW), EntityModelLayerRegistry.registerModelLayer
- Entities: FabricEntityType.Builder.createMob(factory, category, b -> b.defaultAttributes(..).spawnRestriction(..))
