#include "core/WelcomeGiftPlan.h"

#include "Config.h"
#include "DatabaseEnv.h"
#include "Item.h"
#include "Log.h"
#include "Mail.h"
#include "ObjectMgr.h"
#include "Player.h"
#include "ScriptMgr.h"

using namespace WelcomeGifts;

namespace
{
    constexpr char const* CONF_ENABLE  = "WelcomeGifts.Enable";
    constexpr char const* CONF_SUBJECT = "WelcomeGifts.Mail.Subject";
    constexpr char const* CONF_BODY    = "WelcomeGifts.Mail.Body";
    constexpr char const* CONF_ITEMS   = "WelcomeGifts.Items";

    // Default gift = the single openable "Box of Welcome Gifts"; opening it yields the bags + gear.
    constexpr char const* DEFAULT_ITEMS = "900110:1";
    constexpr char const* DEFAULT_SUBJECT = "Box of Welcome Gifts";
    constexpr char const* DEFAULT_BODY =
        "Welcome, adventurer! Please accept these bags and starter gear to help you on your journey.";

    // Number of characters currently on the account (blocking read; only ever runs on a first login).
    uint32 AccountCharacterCount(uint32 accountId)
    {
        CharacterDatabasePreparedStatement* stmt = CharacterDatabase.GetPreparedStatement(CHAR_SEL_SUM_CHARS);
        stmt->SetData(0, accountId);
        if (PreparedQueryResult result = CharacterDatabase.Query(stmt))
            return static_cast<uint32>((*result)[0].Get<uint64>());

        return 0;
    }
}

class WelcomeGiftsPlayerScript : public PlayerScript
{
public:
    WelcomeGiftsPlayerScript() : PlayerScript("WelcomeGiftsPlayerScript") { }

    void OnPlayerFirstLogin(Player* player) override
    {
        if (!player)
            return;

        bool const enabled = sConfigMgr->GetOption<bool>(CONF_ENABLE, false);
        if (!enabled)
            return;

        uint32 const accountId = player->GetSession()->GetAccountId();
        uint32 const charCount = AccountCharacterCount(accountId);

        // Only the account's very first character receives the gift.
        if (!ShouldSend(enabled, charCount))
            return;

        std::string const itemsSpec = sConfigMgr->GetOption<std::string>(CONF_ITEMS, DEFAULT_ITEMS);
        std::vector<GiftItem> const gifts = ParseGiftList(itemsSpec);
        if (gifts.empty())
        {
            LOG_WARN("module.welcomegifts", "No valid items in '{}' -- nothing sent to account {}.", CONF_ITEMS, accountId);
            return;
        }

        std::string const subject = sConfigMgr->GetOption<std::string>(CONF_SUBJECT, DEFAULT_SUBJECT);
        std::string const body = sConfigMgr->GetOption<std::string>(CONF_BODY, DEFAULT_BODY);

        std::vector<MailBatch> const batches = PlanMails(gifts, MAX_MAIL_ITEMS);

        uint32 sentItems = 0;
        for (MailBatch const& batch : batches)
        {
            CharacterDatabaseTransaction trans = CharacterDatabase.BeginTransaction();
            MailDraft draft(subject, body);

            for (GiftItem const& gift : batch)
            {
                if (!sObjectMgr->GetItemTemplate(gift.entry))
                {
                    LOG_WARN("module.welcomegifts", "Skipping unknown item entry {} for account {}.", gift.entry, accountId);
                    continue;
                }

                // Gear is non-stackable: one Item per attachment slot.
                for (uint32 i = 0; i < gift.count; ++i)
                {
                    if (Item* item = Item::CreateItem(gift.entry, 1, player))
                    {
                        item->SaveToDB(trans);
                        draft.AddItem(item);
                        ++sentItems;
                    }
                }
            }

            draft.SendMailTo(trans, MailReceiver(player, player->GetGUID().GetCounter()),
                MailSender(MAIL_NORMAL, 0, MAIL_STATIONERY_GM));
            CharacterDatabase.CommitTransaction(trans);
        }

        LOG_INFO("module.welcomegifts", "Sent {} welcome-gift item(s) in {} mail(s) to {} (account {}).",
            sentItems, batches.size(), player->GetName(), accountId);
    }
};

void AddWelcomeGiftsScripts()
{
    new WelcomeGiftsPlayerScript();
}
