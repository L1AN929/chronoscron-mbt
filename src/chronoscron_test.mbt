/// Native MoonBit test suite (`moon test`) covering leap years, month-end L, step & rollover
test "leap year boundaries 2024 2026 2028 2100 2000" {
  assert_eq(is_leap_year(2024), true)
  assert_eq(is_leap_year(2026), false)
  assert_eq(is_leap_year(2028), true)
  assert_eq(is_leap_year(2100), false)
  assert_eq(is_leap_year(2000), true)
  assert_eq(days_in_month(2028, 2), 29)
  assert_eq(days_in_month(2027, 2), 28)
}

test "minute rollover across leap february 2028" {
  let dt : DateTime = { year: 2028, month: 2, day: 28, hour: 23, minute: 59 }
  let nxt = add_one_minute(dt)
  assert_eq(nxt, { year: 2028, month: 2, day: 29, hour: 0, minute: 0 })
}

test "last day of month L semantics" {
  let expr : CronExpr = {
    raw: "30 23 L * *",
    minute: List([30]), hour: List([23]),
    dom: LastDayOfMonth, month: Wildcard, dow: Wildcard
  }
  let start : DateTime = { year: 2027, month: 2, day: 1, hour: 0, minute: 0 }
  let hits = next_triggers(expr, start, 2)
  assert_eq(hits[0], { year: 2027, month: 2, day: 28, hour: 23, minute: 30 })
  assert_eq(hits[1], { year: 2027, month: 3, day: 31, hour: 23, minute: 30 })
}
