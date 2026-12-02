scoreboard players set #day_ticks zhb.const 24000
execute as @a unless score @s zhb.initialized matches 1 run execute store result score @s zhb.bag_time run time query gametime
execute as @a unless score @s zhb.initialized matches 1 run scoreboard players add @s zhb.bag_time 24000
execute as @a unless score @s zhb.initialized matches 1 run scoreboard players set @s zhb.initialized 1
execute as @a store result score @s zhb.neg run scoreboard players get @s zhb.bag_time
execute as @a scoreboard players operation @s zhb.neg *= -1 zhb.const
execute as @a scoreboard players add @s zhb.neg 24000 zhb.const
execute as @a if score @s zhb.neg matches 0.. if score @s zhb.initialized matches 1 run loot give @s loot zhb:mystery_bag
execute as @a if score @s zhb.neg matches 0.. if score @s zhb.initialized matches 1 run tellraw @s {"text":"[ZHB] 新的一天，你获得了一个神秘奖励袋！","color":"light_purple"}
execute as @a if score @s zhb.neg matches 0.. if score @s zhb.initialized matches 1 run playsound minecraft:entity.experience_orb_pickup player @s
execute as @a if score @s zhb.neg matches 0.. if score @s zhb.initialized matches 1 run execute store result score @s zhb.bag_time run time query gametime
execute as @a if score @s zhb.neg matches 0.. if score @s zhb.initialized matches 1 run scoreboard players add @s zhb.bag_time 24000
schedule function zhb:daily_bag_tick 20
