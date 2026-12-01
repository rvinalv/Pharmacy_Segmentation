SELECT sales.ABDDSId AS pharmacy_id,
       sales.ShMonth AS sh_month,
       sales.SKUID AS sku_id,
       sales.ProvinceId AS province_id,
       sales.CityID AS city_id,
       sales.`Date` AS purchase_date,
       SUM(sales.QTY) AS qty,
       SUM(sales.Val) AS val,
       SUM(sales.QTY_Net) AS qty_net,
       SUM(sales.Val_Net) AS val_net,
       product.brandname AS brand_name,
       product.franchiseiddesc AS franchise
FROM "default"."FactPharmacySales" AS sales
    LEFT JOIN "default"."ProductInfo" AS product
        ON sales.SKUID = product.SKUID
GROUP BY sales.ABDDSId,
         sales.ShMonth,
         sales.SKUID,
         sales.ProvinceId,
         sales.CityID,
         sales.`Date`,
         product.brandname,
         product.franchiseiddesc;