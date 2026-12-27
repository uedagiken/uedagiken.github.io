import { defineCollection } from "astro:content";
import { glob } from "astro/loaders";
import { z } from "astro/zod";

const results = defineCollection({
  loader: glob({ pattern: "**/*.md", base: "./src/content/results" }),
  schema: z.object({
    title: z.string(),
    area: z.enum(["tokyo", "kanagawa", "chiba-saitama"]),
    areaLabel: z.string(),
    depth: z.string().optional().default(""),
    workType: z.string().optional().default(""),
    detail: z.string().optional().default(""),
    featured: z.boolean().optional().default(false),
    order: z.number().optional().default(100),
    mainImage: z.string().optional().default(""),
    gallery: z.array(z.string()).optional().default([])
  })
});

export const collections = { results };
