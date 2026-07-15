#include "WelcomeGiftPlan.h"

#include <algorithm>
#include <sstream>

namespace WelcomeGifts
{
    bool ShouldSend(bool moduleEnabled, uint32_t characterCountIncludingThis)
    {
        return moduleEnabled && characterCountIncludingThis <= 1;
    }

    std::vector<GiftItem> ParseGiftList(std::string const& spec)
    {
        std::vector<GiftItem> gifts;

        std::istringstream stream(spec);
        std::string token;
        while (stream >> token)
        {
            std::string entryPart = token;
            std::string countPart = "1";

            if (std::size_t const colon = token.find(':'); colon != std::string::npos)
            {
                entryPart = token.substr(0, colon);
                countPart = token.substr(colon + 1);
            }

            uint32_t entry = 0;
            uint32_t count = 0;
            try
            {
                std::size_t entryConsumed = 0;
                std::size_t countConsumed = 0;
                unsigned long const entryVal = std::stoul(entryPart, &entryConsumed);
                unsigned long const countVal = std::stoul(countPart, &countConsumed);

                // Reject tokens with trailing junk (e.g. "12x" or "3:4:5").
                if (entryConsumed != entryPart.size() || countConsumed != countPart.size())
                    continue;

                entry = static_cast<uint32_t>(entryVal);
                count = static_cast<uint32_t>(countVal);
            }
            catch (std::exception const&)
            {
                continue;
            }

            if (entry == 0 || count == 0)
                continue;

            gifts.push_back(GiftItem{entry, count});
        }

        return gifts;
    }

    std::vector<MailBatch> PlanMails(std::vector<GiftItem> const& gifts, uint32_t maxPerMail)
    {
        std::vector<MailBatch> batches;
        if (maxPerMail == 0)
            return batches;

        MailBatch current;
        uint32_t used = 0;
        for (GiftItem const& gift : gifts)
        {
            if (gift.entry == 0 || gift.count == 0)
                continue;

            uint32_t remaining = gift.count;
            while (remaining > 0)
            {
                if (used == maxPerMail)
                {
                    batches.push_back(std::move(current));
                    current = MailBatch{};
                    used = 0;
                }

                uint32_t const take = std::min(remaining, maxPerMail - used);
                current.push_back(GiftItem{gift.entry, take});
                used += take;
                remaining -= take;
            }
        }

        if (!current.empty())
            batches.push_back(std::move(current));

        return batches;
    }
}
