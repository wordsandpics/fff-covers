---
layout: default
title: "Advanced display options"
subtitle: "Refine cover text with conditional formatting and fallbacks"
section: Cover content
requirements: [Generate Cover]
guide:
  result: "Cover text with labels, separators, or fallbacks that appear only when useful."
  needs:
    - {label: "A working metadata cover", url: "/start/generate-covers/"}
  see: "Save the edited preset and regenerate covers for books with both full and missing metadata."
previous: {label: "Genre code generator", url: "/display/genres/code-generator/", section: "Cover content"}
next: {label: "Choose by fandom", url: "/choose/fandom/", section: "Choose a cover"}
---

The earlier recipes can create short values such as `Johnlock`, `Fluff`, `34k`, and `WIP`. This page refines how those values appear together. For opening a preset, adding ordinary `{#column}` values, and regenerating covers, see [Generate covers with your metadata]({{ '/start/generate-covers/' | relative_url }}).

For example, once those calculated columns are working, these two lines in Generate Cover's **Contents → Custom text** can produce `Johnlock` on one line and `34k · WIP · Fluff` on the next:

```text
{#short_ships}
{#short_words}{#short_status:| · |}{#genre:| · |}
```

The conditional separators keep the line tidy when Status or Genre is empty. The sections below explain each piece.

## Hide labels and separators when a value is empty

An empty field can leave an unwanted separator behind. `{#genre:| · |}` adds <code> · </code> before Genre only when Genre contains something. `{#short_words:|| words}` adds <code> words</code> after the short word count only when that value exists.

The pattern is `{#column:|before|after}`. The first `|` starts the text added before the value, and the second `|` starts the text added after it. Leave a side empty if you do not need it, but keep both pipes and do not add a third one after the last piece of text.

You can add both a label before a value and text after it:

```
{#short_words:|Length: | words}
```

This shows `Length: 34k words` when the value exists and nothing when it is empty.

## Add a conditional label and line break

The characters `\n` insert a new line. This example displays `Tags:` followed by the genre on the next line, but hides both when Genre is empty:

```
{#genre:|Tags: \n|}
```

## Use a fallback

`{#short_ships:ifempty(Gen)}` displays `Gen` when the ship column is empty. Paste it in **Custom text** wherever you would otherwise use `{#short_ships}`.

## Select the first item

`{#fandom:list_item(0,\,)}` shows only the first value from a comma-separated fandom column. This is useful when a crossover has several fandom values but the cover has room for only one.

## Shorten a long list

To show only the first few items, use this in **Custom text** in place of `{#genre}`:

```
{#genre:sublist(0,3,\,)}
```

This shows up to three genres. Change `3` to show more or fewer.

To limit by length instead, count characters:

```
{#genre:shorten(30,…,0)}
```

A value that is too long is cut to its first 30 characters followed by `…`, and a short one shows as it is. The cut can fall in the middle of a word. Both work with other columns too, such as `{#short_ships}`.

## Save and test the preset

Return to Generate Cover's **Settings** tab and save the preset. Test it on several books, including one with a missing value and one with long metadata. When FanFicFare uses this preset on a later download or update, Generate Cover reads the current values from these columns.

## Limitations

Formatting can hide an empty value, but it cannot create metadata that FanFicFare did not save. Test the result with books that have missing fields, long values, and several tags.
