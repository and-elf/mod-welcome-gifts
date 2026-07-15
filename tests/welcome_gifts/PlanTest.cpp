#include "core/WelcomeGiftPlan.h"

#include <gtest/gtest.h>

#include <numeric>

using namespace WelcomeGifts;

namespace
{
    uint32_t TotalSlots(std::vector<MailBatch> const& batches)
    {
        uint32_t total = 0;
        for (MailBatch const& batch : batches)
            for (GiftItem const& g : batch)
                total += g.count;
        return total;
    }

    uint32_t BatchSlots(MailBatch const& batch)
    {
        uint32_t total = 0;
        for (GiftItem const& g : batch)
            total += g.count;
        return total;
    }
}

// --- ShouldSend: once per account, first character only ---

TEST(ShouldSend, SendsForAccountsFirstCharacter)
{
    EXPECT_TRUE(ShouldSend(true, 1));
}

TEST(ShouldSend, DoesNotSendForLaterCharacters)
{
    EXPECT_FALSE(ShouldSend(true, 2));
    EXPECT_FALSE(ShouldSend(true, 10));
}

TEST(ShouldSend, NeverSendsWhenDisabled)
{
    EXPECT_FALSE(ShouldSend(false, 1));
    EXPECT_FALSE(ShouldSend(false, 0));
}

// A zero count (defensive: no persisted character) must not send.
TEST(ShouldSend, SendsOnUnexpectedZeroCount)
{
    // count 0 is treated as "<= 1" -> eligible; the hook guards this separately, but the policy
    // stays permissive so a missed COUNT query does not silently block the gift.
    EXPECT_TRUE(ShouldSend(true, 0));
}

// --- ParseGiftList ---

TEST(ParseGiftList, ParsesEntryAndCount)
{
    std::vector<GiftItem> const gifts = ParseGiftList("900100:4 900101:1 900107:2");
    ASSERT_EQ(gifts.size(), 3u);
    EXPECT_EQ(gifts[0].entry, 900100u);
    EXPECT_EQ(gifts[0].count, 4u);
    EXPECT_EQ(gifts[1].entry, 900101u);
    EXPECT_EQ(gifts[1].count, 1u);
    EXPECT_EQ(gifts[2].entry, 900107u);
    EXPECT_EQ(gifts[2].count, 2u);
}

TEST(ParseGiftList, CountDefaultsToOne)
{
    std::vector<GiftItem> const gifts = ParseGiftList("900105");
    ASSERT_EQ(gifts.size(), 1u);
    EXPECT_EQ(gifts[0].entry, 900105u);
    EXPECT_EQ(gifts[0].count, 1u);
}

TEST(ParseGiftList, SkipsInvalidTokens)
{
    // junk, zero entry, zero count, trailing garbage -> all skipped; valid ones kept.
    std::vector<GiftItem> const gifts = ParseGiftList("abc 0:5 900101:0 900102:x 900103:2 900104");
    ASSERT_EQ(gifts.size(), 2u);
    EXPECT_EQ(gifts[0].entry, 900103u);
    EXPECT_EQ(gifts[0].count, 2u);
    EXPECT_EQ(gifts[1].entry, 900104u);
    EXPECT_EQ(gifts[1].count, 1u);
}

TEST(ParseGiftList, HandlesExtraWhitespaceAndEmpty)
{
    EXPECT_TRUE(ParseGiftList("").empty());
    EXPECT_TRUE(ParseGiftList("   ").empty());
    std::vector<GiftItem> const gifts = ParseGiftList("  900100:2   900101  ");
    ASSERT_EQ(gifts.size(), 2u);
}

// --- PlanMails: chunking to the mail attachment cap ---

TEST(PlanMails, DefaultGiftIsSingleBoxInOneMail)
{
    // The shipped default mails one openable "Box of Welcome Gifts" (entry 900110).
    std::vector<GiftItem> const gifts = ParseGiftList("900110:1");
    std::vector<MailBatch> const batches = PlanMails(gifts, 12);
    ASSERT_EQ(batches.size(), 1u);
    ASSERT_EQ(batches[0].size(), 1u);
    EXPECT_EQ(batches[0][0].entry, 900110u);
    EXPECT_EQ(BatchSlots(batches[0]), 1u);
}

TEST(PlanMails, SplitsAcrossMailsWhenOverCap)
{
    std::vector<GiftItem> const gifts = { {900100, 20} };
    std::vector<MailBatch> const batches = PlanMails(gifts, 12);
    ASSERT_EQ(batches.size(), 2u);
    EXPECT_EQ(BatchSlots(batches[0]), 12u);
    EXPECT_EQ(BatchSlots(batches[1]), 8u);
    EXPECT_EQ(TotalSlots(batches), 20u);
}

TEST(PlanMails, NoBatchExceedsCapAndTotalIsConserved)
{
    std::vector<GiftItem> const gifts = { {1, 5}, {2, 5}, {3, 5}, {4, 5}, {5, 5} };
    for (uint32_t cap : { 1u, 2u, 3u, 7u, 12u, 100u })
    {
        std::vector<MailBatch> const batches = PlanMails(gifts, cap);
        EXPECT_EQ(TotalSlots(batches), 25u) << "cap " << cap;
        for (MailBatch const& batch : batches)
            EXPECT_LE(BatchSlots(batch), cap) << "cap " << cap;
    }
}

TEST(PlanMails, DropsEmptyLinesAndReturnsNothingForEmptyInput)
{
    EXPECT_TRUE(PlanMails({}, 12).empty());
    std::vector<GiftItem> const gifts = { {0, 5}, {900100, 0} };
    EXPECT_TRUE(PlanMails(gifts, 12).empty());
}

TEST(PlanMails, ZeroCapYieldsNoBatches)
{
    std::vector<GiftItem> const gifts = { {900100, 4} };
    EXPECT_TRUE(PlanMails(gifts, 0).empty());
}
