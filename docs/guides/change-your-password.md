---
title: Change your password
---
Change your password when you think someone else knows it, or when you want a stronger one. The device you use stays logged in, and every other phone and computer is logged out.

To find it: **Account** > **Change your password** (`/portal/account/password`).

## 1. Before you start

- You know your current password. If you forgot it, log out and select **Forgot password?** on the login page (see [Log in and out](log-in-and-out.md)).

## 2. Change it

1. Type your current password in **Current password**.
2. Type the new one in **New password**.
3. Type the new one again in **Confirm new password**.
4. Select **Save password**.

<img src="../images/guides/password-phone-light.webp" alt="Change Password on a phone with the Current password, New password and Confirm new password fields, a line saying that changing your password logs you out on every other phone and computer, and the Save password button">

## 3. What happens next

You see **Password changed. Other devices are logged out** and the form is cleared. You stay logged in on this device. On every other phone or computer, the next thing you open sends you to the login page, where the new password works.

A problem is explained under its field and nothing changes:

| Message | Why |
| :--- | :--- |
| The new passwords don’t match. | **New password** and **Confirm new password** are different. Nothing was sent |
| Your current password is not right. | Check **Current password** |
| Too many wrong passwords. Wait a few minutes and try again. | A wrong current password counts as a failed login. After more wrong tries in a row than the site allows (System Settings **Allow Consecutive Login Attempts**, 10 now), even the right one is refused for **Allow Login After Fail** seconds (60 now). The same lock applies to the login page |
| Choose a stronger password. and a hint | The password is too easy to guess. The site's password policy decides (System Settings **Minimum Password Score**, 2 now). Your name, email and birthday make a password weaker. A few unusual words with a number work well |

> **Note:** Staff cannot see your password. If you are locked out, wait for the time above, or select **Forgot password?** on the login page.

## 4. Related pages

- [Update your profile](update-your-profile.md)
- [Log in and out](log-in-and-out.md)
- [API methods](../reference/api.md#update_password)
