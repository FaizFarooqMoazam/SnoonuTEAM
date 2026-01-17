# format
# py {kpi_file}.py --order doha_test_orders_50.csv --couriers doha_couriers_50.csv --assignment {solution}.csv

## Examples

# Baseline closest pickup (1-to-1 CSV)
py kpi_avg_delivery_time.py --orders doha_test_orders_50.csv --couriers doha_couriers_50.csv --assignment baseline_closest_pickup_assignment.csv
py kpi_extreme_delays.py    --orders doha_test_orders_50.csv --couriers doha_couriers_50.csv --assignment baseline_closest_pickup_assignment.csv
py kpi_total_distance.py    --orders doha_test_orders_50.csv --couriers doha_couriers_50.csv --assignment baseline_closest_pickup_assignment.csv
py kpi_courier_utilization.py --orders doha_test_orders_50.csv --couriers doha_couriers_50.csv --assignment baseline_closest_pickup_assignment.csv

py kpi_avg_delivery_time.py --orders doha_test_orders_50.csv --couriers doha_couriers_50.csv --assignment optimal_1to1_assignment.csv
py kpi_extreme_delays.py    --orders doha_test_orders_50.csv --couriers doha_couriers_50.csv --assignment optimal_1to1_assignment.csv
py kpi_total_distance.py    --orders doha_test_orders_50.csv --couriers doha_couriers_50.csv --assignment optimal_1to1_assignment.csv
py kpi_courier_utilization.py --orders doha_test_orders_50.csv --couriers doha_couriers_50.csv --assignment optimal_1to1_assignment.csv

# Optimal batched MILP (route CSV with sequence)
py kpi_avg_delivery_time.py --orders doha_test_orders_50.csv --couriers doha_couriers_50.csv --assignment optimal_batched_assignment.csv
py kpi_extreme_delays.py    --orders doha_test_orders_50.csv --couriers doha_couriers_50.csv --assignment optimal_batched_assignment.csv
py kpi_total_distance.py    --orders doha_test_orders_50.csv --couriers doha_couriers_50.csv --assignment optimal_batched_assignment.csv
py kpi_courier_utilization.py --orders doha_test_orders_50.csv --couriers doha_couriers_50.csv --assignment optimal_batched_assignment.csv
