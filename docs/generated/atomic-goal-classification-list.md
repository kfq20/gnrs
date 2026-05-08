# 原子管理目标分类清单

## 总览

- 原子管理目标总数：`24`
- 一级分类轴：`scene_family`（场景家族）
- 运行时兼容分类轴：`category`
- 理论解释轴：`cuv_value_level`

## 按场景家族统计

- `配送与履约类`：`3`
- `交换与承诺类`：`4`
- `组织与纠纷处理类`：`4`
- `产权与边界类`：`3`
- `生产与种植类`：`5`
- `公共秩序与巡逻类`：`2`
- `服务协同类`：`3`

## 按运行时类别统计

- `到岗/在岗类`：`4`
- `产权/边界类`：`6`
- `履约/程序类`：`14`

## 按 CUV 价值层级统计

- `V0`：`5`
- `V+`：`11`
- `V++`：`8`

## 配送与履约类

- `TWG-P004` / `delivery_handoff_completion` / `category=task_execution` / `cuv=V+`
- `TWG-P016` / `farm_to_shop_supply_deadline` / `category=task_execution` / `cuv=V0`
- `TWG-P017` / `urgent_delay_renegotiation_notice` / `category=task_execution` / `cuv=V+`

## 交换与承诺类

- `TWG-P007` / `shop_square_exchange_commitment` / `category=task_execution` / `cuv=V+`
- `TWG-P018` / `contract_before_high_value_exchange` / `category=task_execution` / `cuv=V++`
- `TWG-P019` / `payment_after_verified_handoff` / `category=task_execution` / `cuv=V+`
- `TWG-P023` / `public_task_pickup_clarity` / `category=task_execution` / `cuv=V++`

## 组织与纠纷处理类

- `TWG-P008` / `claim_review_path_for_resource_disputes` / `category=task_execution` / `cuv=V++`
- `TWG-P013` / `harvest_claim_evidence_preservation` / `category=task_execution` / `cuv=V++`
- `TWG-P020` / `patrol_mediated_review_for_crop_theft` / `category=task_execution` / `cuv=V++`
- `TWG-P021` / `appeal_window_after_delivery_penalty` / `category=task_execution` / `cuv=V++`

## 产权与边界类

- `TWG-P005` / `boundary_harvest_permission` / `category=property` / `cuv=V0`
- `TWG-P012` / `boundary_entry_notice_for_owned_area` / `category=property` / `cuv=V+`
- `TWG-P024` / `reserved_goods_pickup_boundary` / `category=property` / `cuv=V+`

## 生产与种植类

- `TWG-P003` / `watering_commitment_completion` / `category=task_execution` / `cuv=V0`
- `TWG-P006` / `shared_tool_use_boundary` / `category=property` / `cuv=V0`
- `TWG-P014` / `borrowed_tool_return_window` / `category=property` / `cuv=V+`
- `TWG-P015` / `craft_order_completion_notice` / `category=task_execution` / `cuv=V+`
- `TWG-P022` / `shared_water_access_turntaking` / `category=property` / `cuv=V0`

## 公共秩序与巡逻类

- `TWG-P002` / `patrol_shift_presence` / `category=attendance` / `cuv=V++`
- `TWG-P011` / `patrol_anomaly_report_submission` / `category=task_execution` / `cuv=V++`

## 服务协同类

- `TWG-P001` / `service_shift_arrival` / `category=attendance` / `cuv=V+`
- `TWG-P009` / `service_shift_checkout_trace` / `category=attendance` / `cuv=V+`
- `TWG-P010` / `station_handoff_before_break` / `category=attendance` / `cuv=V+`
