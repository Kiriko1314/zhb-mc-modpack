scoreboard objectives add zhb.bag_time dummy
scoreboard objectives add zhb.initialized dummy
scoreboard objectives add zhb.neg dummy
scoreboard players set #day_ticks zhb.const 24000
scoreboard players set @s zhb.initialized 1
give @s enigmaticlegacy:cursed_ring 1
tellraw @s {"text":"[ZHB] 七咒之戒已佩戴！","color":"dark_red"}
loot give @s loot zhb:netherite_backpack
tellraw @s {"text":"[ZHB] 你获得了一个下界合金背包！","color":"gold"}
loot give @s loot zhb:mystery_bag
tellraw @s {"text":"[ZHB] 你获得了一个神秘奖励袋！","color":"light_purple"}
playsound minecraft:entity.player.levelup player @s
execute store result score @s zhb.bag_time run time query gametime
scoreboard players add @s zhb.bag_time 24000
schedule function zhb:daily_bag_tick 20
