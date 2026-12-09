import type { CatalogResource, LocationKind, TrackingMode } from "../../api/catalog";

export const resources = {
  locations: {
    title: "Места хранения",
    add: "Добавить место",
    detail: "Карточка места",
    code: "Код",
  },
  categories: {
    title: "Категории",
    add: "Добавить категорию",
    detail: "Карточка категории",
    code: "Код",
  },
  "item-types": {
    title: "Типы техники",
    add: "Добавить тип",
    detail: "Карточка типа",
    code: "Код",
  },
  manufacturers: {
    title: "Производители",
    add: "Добавить производителя",
    detail: "Карточка производителя",
    code: "",
  },
  "item-models": {
    title: "Модели",
    add: "Добавить модель",
    detail: "Карточка модели",
    code: "SKU",
  },
} satisfies Record<CatalogResource, { title: string; add: string; detail: string; code: string }>;

export const locationKinds: Record<LocationKind, string> = {
  site: "Площадка",
  warehouse: "Склад",
  room: "Помещение",
  shelf: "Стеллаж",
  bin: "Ячейка",
};

export const trackingModes: Record<TrackingMode, string> = {
  SERIALIZED: "Поштучный",
  QUANTITY: "Количественный",
};

export const states = {
  active: "Активные",
  archived: "Архивные",
  all: "Все",
};
