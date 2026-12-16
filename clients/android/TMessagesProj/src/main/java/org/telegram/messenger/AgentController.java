package org.telegram.messenger;

import android.text.TextUtils;

import org.telegram.tgnet.ConnectionsManager;
import org.telegram.tgnet.SerializedData;
import org.telegram.tgnet.TLRPC;
import org.telegram.tgnet.tl.TL_agent;

import java.util.ArrayList;

public final class AgentController {

    public final int currentAccount;

    public final ArrayList<TL_agent.agentProvider> providers = new ArrayList<>();
    public long providersHash;
    public TL_agent.settings settings;
    /** The settings came from the server in this session (not only the kept ones). */
    public boolean settingsLoaded;

    public AgentController(int currentAccount) {
        this.currentAccount = currentAccount;
        restoreSettings();
    }

    // the last settings, kept: an agent chat opened before they load (the app just started) has its model chips at once
    private void restoreSettings() {
        final String hex = MessagesController.getMainSettings(currentAccount).getString("agentSettings", null);
        if (TextUtils.isEmpty(hex)) return;
        try {
            final SerializedData data = new SerializedData(Utilities.hexToBytes(hex));
            settings = TL_agent.settings.TLdeserialize(data, data.readInt32(false), false);
            data.cleanup();
        } catch (Exception e) {
            FileLog.e(e);
        }
    }

    private void saveSettings() {
        String hex = null;
        if (settings != null) {
            final SerializedData data = new SerializedData(settings.getObjectSize());
            settings.serializeToStream(data);
            hex = Utilities.bytesToHex(data.toByteArray());
            data.cleanup();
        }
        MessagesController.getMainSettings(currentAccount).edit().putString("agentSettings", hex).apply();
    }

    public static AgentController getInstance(int currentAccount) {
        return MessagesController.getInstance(currentAccount).getAgentController();
    }

    public boolean isAgentBot(long userId) {
        return AppGlobalConfig.getInstance(currentAccount).agentBotIds.contains(userId);
    }

    public TL_agent.agentProvider getProvider(String id) {
        for (int i = 0; i < providers.size(); ++i) {
            if (TextUtils.equals(providers.get(i).id, id)) {
                return providers.get(i);
            }
        }
        return null;
    }

    public boolean isConnected(String provider) {
        if (settings == null) return false;
        for (int i = 0; i < settings.keys.size(); ++i) {
            if (TextUtils.equals(settings.keys.get(i).provider, provider)) {
                return true;
            }
        }
        return false;
    }

    private int providersRequestId = -1;
    private long providersRequestedTime;
    public void loadProviders() {
        if (providersRequestId >= 0) return;
        if (!providers.isEmpty() && System.currentTimeMillis() - providersRequestedTime < 30 * 60 * 1000) return;
        final TL_agent.getProviders req = new TL_agent.getProviders();
        req.hash = providersHash;
        providersRequestId = ConnectionsManager.getInstance(currentAccount).sendRequestTyped(req, AndroidUtilities::runOnUIThread, (res, err) -> {
            providersRequestId = -1;
            if (res instanceof TL_agent.TL_providers) {
                providersRequestedTime = System.currentTimeMillis();
                providersHash = ((TL_agent.TL_providers) res).hash;
                providers.clear();
                providers.addAll(((TL_agent.TL_providers) res).providers);
                notifyUpdate();
            } else if (res instanceof TL_agent.TL_providersNotModified) {
                providersRequestedTime = System.currentTimeMillis();
            }
        });
    }

    private int settingsRequestId = -1;
    public void loadSettings() {
        if (settingsRequestId >= 0) return;
        settingsRequestId = ConnectionsManager.getInstance(currentAccount).sendRequestTyped(new TL_agent.getSettings(), AndroidUtilities::runOnUIThread, (res, err) -> {
            settingsRequestId = -1;
            if (res != null) {
                settingsLoaded = true;
                applySettings(res);
            }
        });
    }

    public void load() {
        loadProviders();
        loadSettings();
    }

    public void applySettings(TL_agent.settings settings) {
        this.settings = settings;
        saveSettings();
        notifyUpdate();
    }

    public void connect(String provider, String key, Utilities.Callback<TLRPC.TL_error> done) {
        final TL_agent.connect req = new TL_agent.connect();
        req.provider = provider;
        req.key = key;
        ConnectionsManager.getInstance(currentAccount).sendRequestTyped(req, AndroidUtilities::runOnUIThread, (res, err) -> {
            if (res != null) {
                applySettings(res);
            }
            if (done != null) {
                done.run(err);
            }
        });
    }

    public void disconnect(String provider) {
        final TL_agent.disconnect req = new TL_agent.disconnect();
        req.provider = provider;
        ConnectionsManager.getInstance(currentAccount).sendRequestTyped(req, AndroidUtilities::runOnUIThread, (res, err) -> {
            if (res != null) {
                applySettings(res);
            }
        });
    }

    public void setActiveProvider(String provider) {
        if (settings != null) {
            settings.active_provider = provider;
            notifyUpdate();
        }
        final TL_agent.setActiveProvider req = new TL_agent.setActiveProvider();
        req.provider = provider;
        ConnectionsManager.getInstance(currentAccount).sendRequestTyped(req, AndroidUtilities::runOnUIThread, (res, err) -> {
            if (res != null) {
                applySettings(res);
            } else {
                loadSettings();
            }
        });
    }

    public static final String EFFORT_FAST = "fast";
    public static final String EFFORT_MEDIUM = "medium";
    public static final String EFFORT_EXPERT = "expert";
    public static final String EFFORT_ULTRA = "ultra";
    public static final String[] EFFORTS = { EFFORT_FAST, EFFORT_MEDIUM, EFFORT_EXPERT, EFFORT_ULTRA };

    public String getEffort() {
        return settings == null || TextUtils.isEmpty(settings.effort) ? EFFORT_MEDIUM : settings.effort;
    }

    public int loadModels(String provider, String query, String offset, int limit, Utilities.Callback2<TL_agent.TL_models, TLRPC.TL_error> done) {
        final TL_agent.getModels req = new TL_agent.getModels();
        req.provider = provider;
        req.query = TextUtils.isEmpty(query) ? null : query;
        req.offset = TextUtils.isEmpty(offset) ? null : offset;
        req.limit = limit;
        return ConnectionsManager.getInstance(currentAccount).sendRequestTyped(req, AndroidUtilities::runOnUIThread, done);
    }

    public void setModel(TL_agent.agentModel model, Utilities.Callback<TLRPC.TL_error> done) {
        if (settings != null) {
            settings.model = model.id;
            settings.model_name = model.name;
            settings.effort_supported = model.effort_supported;
            notifyUpdate();
        }
        final TL_agent.setModel req = new TL_agent.setModel();
        req.model = model.id;
        ConnectionsManager.getInstance(currentAccount).sendRequestTyped(req, AndroidUtilities::runOnUIThread, (res, err) -> {
            if (res != null) {
                applySettings(res);
            } else {
                loadSettings();
            }
            if (done != null) {
                done.run(err);
            }
        });
    }

    public void setEffort(String effort, Utilities.Callback<TLRPC.TL_error> done) {
        if (settings != null) {
            settings.effort = effort;
            notifyUpdate();
        }
        final TL_agent.setEffort req = new TL_agent.setEffort();
        req.effort = effort;
        ConnectionsManager.getInstance(currentAccount).sendRequestTyped(req, AndroidUtilities::runOnUIThread, (res, err) -> {
            if (res != null) {
                applySettings(res);
            } else {
                loadSettings();
            }
            if (done != null) {
                done.run(err);
            }
        });
    }

    /* Recent models of a provider: the last picks, kept (the model menu's "Recent" section) */

    public static final int RECENT_MODELS_COUNT = 4;

    public ArrayList<TL_agent.agentModel> getRecentModels(String provider) {
        final ArrayList<TL_agent.agentModel> result = new ArrayList<>();
        if (TextUtils.isEmpty(provider)) return result;
        final String hex = MessagesController.getMainSettings(currentAccount).getString("agentRecentModels_" + provider, null);
        if (TextUtils.isEmpty(hex)) return result;
        try {
            final SerializedData data = new SerializedData(Utilities.hexToBytes(hex));
            final int count = data.readInt32(false);
            for (int i = 0; i < count; ++i) {
                final TL_agent.agentModel model = TL_agent.agentModel.TLdeserialize(data, data.readInt32(false), false);
                if (model != null && !TextUtils.isEmpty(model.id)) {
                    result.add(model);
                }
            }
            data.cleanup();
        } catch (Exception e) {
            FileLog.e(e);
        }
        return result;
    }

    public void addRecentModel(String provider, TL_agent.agentModel model) {
        if (TextUtils.isEmpty(provider) || model == null || TextUtils.isEmpty(model.id)) return;
        final ArrayList<TL_agent.agentModel> recent = getRecentModels(provider);
        for (int i = recent.size() - 1; i >= 0; --i) {
            if (TextUtils.equals(recent.get(i).id, model.id)) {
                recent.remove(i);
            }
        }
        recent.add(0, model);
        while (recent.size() > RECENT_MODELS_COUNT) {
            recent.remove(recent.size() - 1);
        }
        int size = 4;
        for (TL_agent.agentModel m : recent) {
            size += m.getObjectSize();
        }
        final SerializedData data = new SerializedData(size);
        data.writeInt32(recent.size());
        for (TL_agent.agentModel m : recent) {
            m.serializeToStream(data);
        }
        final String hex = Utilities.bytesToHex(data.toByteArray());
        data.cleanup();
        MessagesController.getMainSettings(currentAccount).edit().putString("agentRecentModels_" + provider, hex).apply();
    }

    public void notifyUpdate() {
        NotificationCenter.getInstance(currentAccount).postNotificationName(NotificationCenter.agentSettingsUpdated);
    }
}
