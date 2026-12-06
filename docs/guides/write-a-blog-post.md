---
title: Write a blog post
---
Blog posts are standard Frappe **Blog Posts**, shown at `/blog` in the same look as the rest of the public site. A writer saves a draft and a **Website Manager** approves it, so nothing goes live without a second look. The same steps apply when the AI employee writes posts later: it is a user with the **Blogger** role.

![The blog list on a laptop with the newest post shown large](../images/guides/website-blog-list-light.webp)

## 1. Write the post

1. In Desk open **Blog Post** (`/app/blog-post`) and click **+ Add Blog Post**.
2. Fill **Title**, **Category**, **Blogger** and **Blog Intro** (one or two sentences, shown on the list and in Google). Set **Meta Description** to whole sentences, about 150 characters.
3. Choose **Content Type** *Rich Text* or *HTML*, write the text, and set a public **Meta Image**. It is the picture beside the title and on the list. Add pictures in the text from **Attach**. Photos you attach to a post become small webp files by themselves.
4. Save. The post is a **Draft**. Comments and likes are off for new posts.

## 2. Send it for review and publish

1. A writer clicks **Actions → Send for review**. The state becomes **In Review**.
2. A Website Manager reads it, then clicks **Approve and publish**. Only a Website Manager can publish; anyone else gets an error.
3. The post appears at `/blog/<category>/<title>` and in `/blog` (twelve to a page, newest first). Older posts stay reachable through the page links at the bottom of the list.

To take a post down choose **Unpublish**. To return it to the writer choose **Send back**.

![A blog post with its title beside the photo and the estimate card next to the text](../images/guides/website-blog-post-light.webp)

## What every post gets

- The Evergro header and footer, and a **Get a free estimate** card that follows the reader on a laptop.
- A link in `/sitemap.xml` and `/rss.xml`, a canonical address and Open Graph and Twitter cards (the picture is the **Meta Image**), so Google and social networks show it well.
- `Article` and breadcrumb data for Google, from the title, the Blogger, the published date and the Meta Image.
- Size and lazy loading on every picture in the text.
- Up to three more posts under it.

Write the **Meta Description** yourself. Frappe cuts it at 140 characters, so end the sentence before that. The page title is the post title plus the company name.

## Other public pages

The home, About, Services, Projects and Contact pages are part of the app. Privacy and Terms are too, with a contents list on the side. [How the website is put together](how-the-website-is-put-together.md) explains where each one comes from and how to change it.

![The projects page with a large feature photo and a mosaic of the others](../images/guides/website-projects-light.webp)

![The privacy policy with a contents list beside the text](../images/guides/website-privacy-light.webp)

On a phone the header shows only the icon and a menu button.

![The home page on a phone](../images/guides/website-home-phone-light.webp)

The menu links and the footer links come from **Website Settings** (`/app/website-settings`): **Top Bar Items** for the header and **Footer Items** for the footer. A footer link that starts with `http` and is named Facebook, Instagram, TikTok or WhatsApp shows as that network's icon.
