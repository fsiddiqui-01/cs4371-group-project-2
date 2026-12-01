from pyspark.sql import SparkSession, functions as F, Window

spark = (SparkSession.builder.appName("t1").master("local[*]")
         .config("spark.sql.shuffle.partitions", "8").config("spark.sql.ansi.enabled", "false").getOrCreate())
spark.sparkContext.setLogLevel("ERROR")

raw = spark.read.parquet("raw.parquet")
log = []

def step(df, name, prev):
    n = df.count()
    log.append(f"{name}: {n} (removed {prev - n})")
    return df, n

# quick checks, copy these outputs into your report notes
raw.groupBy("nibrs_crime_against_category").count().show()
raw.groupBy("neighborhood").count().orderBy("count").show(100, False)

df = raw.withColumn("ts", F.to_timestamp("offense_date"))
n0 = df.count()
log.append(f"start: {n0}")

df, n = step(df.dropDuplicates(["offense_id"]), "after removing duplicates", n0)
df, n = step(df.filter(F.col("ts").isNotNull()), "after removing rows without a date", n)
nb = F.upper(F.trim(F.col("neighborhood")))
df, n = step(df.filter(F.col("neighborhood").isNotNull() & ~nb.isin("-", "", "NAN", "NONE", "UNKNOWN", "OOJ")),
             "after removing rows without a neighbourhood", n)
df = (df.withColumn("lat", F.col("latitude").cast("double"))
        .withColumn("lon", F.col("longitude").cast("double")))
df, n = step(df.filter(F.col("lat").between(47.48, 47.74) & F.col("lon").between(-122.44, -122.23)),
             "after removing invalid coordinates / outside Seattle", n)

df = df.withColumn("category",
    F.when(F.col("nibrs_crime_against_category") == "PERSON", "persons")
     .when(F.col("nibrs_crime_against_category") == "PROPERTY", "property")
     .otherwise("other"))
df = df.withColumn("year", F.year("ts")).withColumn("month", F.month("ts"))
df = df.withColumn("neighborhood", F.trim("neighborhood"))
df = df.filter(F.col("year").between(2022, 2024))
df.cache()

g = ["neighborhood", "year", "month"]
agg = df.groupBy(g).agg(
    F.count("*").alias("total"),
    F.sum((F.col("category") == "persons").cast("int")).alias("persons"),
    F.sum((F.col("category") == "property").cast("int")).alias("property"),
    F.sum((F.col("category") == "other").cast("int")).alias("other"))

w = Window.partitionBy(*g).orderBy(F.desc("n"), F.asc("offense_sub_category"))
counts = df.groupBy(*g, "offense_sub_category").agg(F.count("*").alias("n"))
ranked = counts.withColumn("r", F.row_number().over(w)).filter("r <= 3")
top = ranked.groupBy(*g).agg(
    *[F.max(F.when(F.col("r") == i, F.col("offense_sub_category"))).alias(f"top{i}") for i in (1, 2, 3)],
    *[F.max(F.when(F.col("r") == i, F.col("n"))).alias(f"top{i}_n") for i in (1, 2, 3)])

out = agg.join(top, g, "left").orderBy(*g)
out.write.mode("overwrite").parquet("neighbourhood_month.parquet")
out.toPandas().to_csv("neighbourhood_month.csv", index=False)  # easy copy for teammates

n_hood = df.select("neighborhood").distinct().count()
dmin, dmax = df.agg(F.min("ts"), F.max("ts")).first()
with open("t1_summary.txt", "w") as f:
    f.write("\n".join(log))
    f.write(f"\nnumber of neighbourhoods: {n_hood}")
    f.write(f"\ndate range: {dmin} to {dmax}")
    f.write(f"\nsummary table rows: {out.count()}\n")
print(open("t1_summary.txt").read())
