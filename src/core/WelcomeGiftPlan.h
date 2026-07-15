#ifndef MOD_WELCOME_GIFTS_SRC_CORE_WELCOMEGIFTPLAN_H
#define MOD_WELCOME_GIFTS_SRC_CORE_WELCOMEGIFTPLAN_H

#include <cstdint>
#include <string>
#include <vector>

// Pure, game-header-free decision logic for mod-welcome-gifts. Kept dependency-free so the
// standalone gtest target (tests/standalone) can build it in seconds without the worldserver.
namespace WelcomeGifts
{
    // One gift line: an item entry and how many copies to attach.
    struct GiftItem
    {
        uint32_t entry = 0;
        uint32_t count = 0;
    };

    // A single mail's worth of attachments (<= maxPerMail slots; each copy occupies one slot).
    using MailBatch = std::vector<GiftItem>;

    // The welcome gift is due only when the module is enabled and this is the account's very first
    // character. At OnPlayerFirstLogin the character is already persisted, so a count of exactly 1
    // means it is the first.
    bool ShouldSend(bool moduleEnabled, uint32_t characterCountIncludingThis);

    // Parse a whitespace-separated "entry:count" list (e.g. "900100:4 900101:1"). The ":count" is
    // optional and defaults to 1. Tokens that are non-numeric, have entry 0, or count 0 are skipped.
    std::vector<GiftItem> ParseGiftList(std::string const& spec);

    // Split the gift list into mail batches of at most maxPerMail attachment slots. Non-stackable
    // gear means each copy is one slot, so a single GiftItem may be split across batches. Zero-entry
    // / zero-count lines are dropped; maxPerMail == 0 yields no batches.
    std::vector<MailBatch> PlanMails(std::vector<GiftItem> const& gifts, uint32_t maxPerMail);
}

#endif // MOD_WELCOME_GIFTS_SRC_CORE_WELCOMEGIFTPLAN_H
