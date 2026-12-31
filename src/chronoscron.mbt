/// ChronosCron-MBT — Native MoonBit Zero-Dependency Cron Engine
/// Author: Cui Jirui (L1AN9) | IDEA MoonBit Online Open-Source Hackathon

pub struct DateTime {
  year : Int
  month : Int
  day : Int
  hour : Int
  minute : Int
} derive(Show, Eq)

pub enum FieldRule {
  Wildcard
  Step(Int)
  Range(Int, Int, Int)
  List(Array[Int])
  LastDayOfMonth
} derive(Show, Eq)

pub struct CronExpr {
  raw : String
  minute : FieldRule
  hour : FieldRule
  dom : FieldRule
  month : FieldRule
  dow : FieldRule
} derive(Show, Eq)

pub struct ContentionSlot {
  timestamp : DateTime
  jobs : Array[String]
} derive(Show, Eq)

/// Gregorian leap year check (exact 4 / 100 / 400 rule)
pub fn is_leap_year(year : Int) -> Bool {
  (year % 4 == 0 && year % 100 != 0) || (year % 400 == 0)
}

/// Exact days in month handling February leap years
pub fn days_in_month(year : Int, month : Int) -> Int {
  match month {
    1 | 3 | 5 | 7 | 8 | 10 | 12 => 31
    4 | 6 | 9 | 11 => 30
    2 => if is_leap_year(year) { 29 } else { 28 }
    _ => 30
  }
}

/// Sakamoto day-of-week algorithm (0=Sunday .. 6=Saturday)
pub fn day_of_week(year : Int, month : Int, day : Int) -> Int {
  let t = [0, 3, 2, 5, 0, 3, 5, 1, 4, 6, 2, 4]
  let y = if month < 3 { year - 1 } else { year }
  (y + y / 4 - y / 100 + y / 400 + t[month - 1] + day) % 7
}

/// Match a single calendar value against a parsed FieldRule
pub fn match_rule(rule : FieldRule, value : Int, min_v : Int, max_v : Int) -> Bool {
  match rule {
    Wildcard => true
    Step(n) => n > 0 && (value - min_v) % n == 0
    Range(lo, hi, step) => value >= lo && value <= hi && step > 0 && (value - lo) % step == 0
    List(vals) => {
      let mut found = false
      for v in vals {
        if v == value { found = true }
      }
      found
    }
    LastDayOfMonth => value == max_v
  }
}

/// Advance DateTime by exactly +1 minute with full month/leap-year rollover
pub fn add_one_minute(dt : DateTime) -> DateTime {
  let mut m = dt.minute + 1
  let mut h = dt.hour
  let mut d = dt.day
  let mut mo = dt.month
  let mut y = dt.year
  if m >= 60 {
    m = 0
    h = h + 1
    if h >= 24 {
      h = 0
      d = d + 1
      if d > days_in_month(y, mo) {
        d = 1
        mo = mo + 1
        if mo > 12 {
          mo = 1
          y = y + 1
        }
      }
    }
  }
  { year: y, month: mo, day: d, hour: h, minute: m }
}

/// Evaluate whether a CronExpr fires at DateTime `dt`
pub fn matches(expr : CronExpr, dt : DateTime) -> Bool {
  let max_d = days_in_month(dt.year, dt.month)
  let dow = day_of_week(dt.year, dt.month, dt.day)
  match_rule(expr.minute, dt.minute, 0, 59) &&
  match_rule(expr.hour, dt.hour, 0, 23) &&
  match_rule(expr.dom, dt.day, 1, max_d) &&
  match_rule(expr.month, dt.month, 1, 12) &&
  match_rule(expr.dow, dow, 0, 6)
}

/// Compute the next `count` trigger timestamps starting strictly after `start`
pub fn next_triggers(expr : CronExpr, start : DateTime, count : Int) -> Array[DateTime] {
  let out : Array[DateTime] = []
  let mut cur = add_one_minute(start)
  let mut guard = 0
  while out.length() < count && guard < 2108160 {
    if matches(expr, cur) {
      out.push(cur)
    }
    cur = add_one_minute(cur)
    guard = guard + 1
  }
  out
}
