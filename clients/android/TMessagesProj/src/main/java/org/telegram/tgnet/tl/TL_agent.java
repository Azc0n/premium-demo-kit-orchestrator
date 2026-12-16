package org.telegram.tgnet.tl;

import org.telegram.tgnet.InputSerializedData;
import org.telegram.tgnet.OutputSerializedData;
import org.telegram.tgnet.TLMethod;
import org.telegram.tgnet.TLObject;
import org.telegram.tgnet.TLRPC;
import org.telegram.tgnet.Vector;

import java.util.ArrayList;

public class TL_agent {

    public static class agentProvider extends TLObject {
        public static final int constructor = 0x47327c87;

        public int flags;
        public String id;
        public String title;
        public String vendor;
        public String key_url;
        public boolean models_searchable;
        public long icon_emoji_id;

        public static agentProvider TLdeserialize(InputSerializedData stream, int constructor, boolean exception) {
            return TLdeserialize(agentProvider.class, constructor == agentProvider.constructor ? new agentProvider() : null, stream, constructor, exception);
        }

        @Override
        public void readParams(InputSerializedData stream, boolean exception) {
            flags = stream.readInt32(exception);
            id = stream.readString(exception);
            title = stream.readString(exception);
            vendor = stream.readString(exception);
            key_url = stream.readString(exception);
            models_searchable = hasFlag(flags, FLAG_0);
            if (hasFlag(flags, FLAG_1)) {
                icon_emoji_id = stream.readInt64(exception);
            }
        }

        @Override
        public void serializeToStream(OutputSerializedData stream) {
            stream.writeInt32(constructor);
            serializeParams(stream);
        }

        public void serializeParams(OutputSerializedData stream) {
            flags = setFlag(flags, FLAG_0, models_searchable);
            stream.writeInt32(flags);
            stream.writeString(id);
            stream.writeString(title);
            stream.writeString(vendor);
            stream.writeString(key_url);
            if (hasFlag(flags, FLAG_1)) {
                stream.writeInt64(icon_emoji_id);
            }
        }
    }

    public static class Providers extends TLObject {

        public static Providers TLdeserialize(InputSerializedData stream, int constructor, boolean exception) {
            return TLdeserialize(Providers.class, fromConstructor(constructor), stream, constructor, exception);
        }

        private static Providers fromConstructor(int constructor) {
            switch (constructor) {
                case TL_providers.constructor:            return new TL_providers();
                case TL_providersNotModified.constructor: return new TL_providersNotModified();
            }
            return null;
        }
    }
    public static class TL_providersNotModified extends Providers {
        public static final int constructor = 0x43f756ad;

        @Override
        public void readParams(InputSerializedData stream, boolean exception) {}
        @Override
        public void serializeToStream(OutputSerializedData stream) {
            stream.writeInt32(constructor);
        }
    }
    // Not `providers`: next to `Providers` it would be the same .class file on a case-insensitive disk (macOS).
    public static class TL_providers extends Providers {
        public static final int constructor = 0x872297f2;

        public long hash;
        public ArrayList<agentProvider> providers = new ArrayList<>();

        @Override
        public void readParams(InputSerializedData stream, boolean exception) {
            hash = stream.readInt64(exception);
            providers = Vector.deserialize(stream, agentProvider::TLdeserialize, exception);
        }

        @Override
        public void serializeToStream(OutputSerializedData stream) {
            stream.writeInt32(constructor);
            stream.writeInt64(hash);
            Vector.serialize(stream, providers);
        }
    }

    public static class providerKey extends TLObject {
        public static final int constructor = 0x784d7e10;

        public String provider;
        public String key_last4;
        public int date_connected;

        public static providerKey TLdeserialize(InputSerializedData stream, int constructor, boolean exception) {
            return TLdeserialize(providerKey.class, constructor == providerKey.constructor ? new providerKey() : null, stream, constructor, exception);
        }

        @Override
        public void readParams(InputSerializedData stream, boolean exception) {
            provider = stream.readString(exception);
            key_last4 = stream.readString(exception);
            date_connected = stream.readInt32(exception);
        }

        @Override
        public void serializeToStream(OutputSerializedData stream) {
            stream.writeInt32(constructor);
            stream.writeString(provider);
            stream.writeString(key_last4);
            stream.writeInt32(date_connected);
        }
    }

    public static class settings extends TLObject {
        public static final int constructor = 0x41ff3dd7;

        public int flags;
        public boolean effort_supported;
        public ArrayList<providerKey> keys = new ArrayList<>();
        public String active_provider;
        public String model;
        public String model_name;
        public String effort;

        public static settings TLdeserialize(InputSerializedData stream, int constructor, boolean exception) {
            return TLdeserialize(settings.class, constructor == settings.constructor ? new settings() : null, stream, constructor, exception);
        }

        @Override
        public void readParams(InputSerializedData stream, boolean exception) {
            flags = stream.readInt32(exception);
            effort_supported = hasFlag(flags, FLAG_4);
            keys = Vector.deserialize(stream, providerKey::TLdeserialize, exception);
            if (hasFlag(flags, FLAG_0)) {
                active_provider = stream.readString(exception);
            }
            if (hasFlag(flags, FLAG_1)) {
                model = stream.readString(exception);
            }
            if (hasFlag(flags, FLAG_2)) {
                model_name = stream.readString(exception);
            }
            if (hasFlag(flags, FLAG_3)) {
                effort = stream.readString(exception);
            }
        }

        @Override
        public void serializeToStream(OutputSerializedData stream) {
            stream.writeInt32(constructor);
            serializeParams(stream);
        }

        public void serializeParams(OutputSerializedData stream) {
            flags = setFlag(flags, FLAG_0, active_provider != null);
            flags = setFlag(flags, FLAG_1, model != null);
            flags = setFlag(flags, FLAG_2, model_name != null);
            flags = setFlag(flags, FLAG_3, effort != null);
            flags = setFlag(flags, FLAG_4, effort_supported);
            stream.writeInt32(flags);
            Vector.serialize(stream, keys);
            if (hasFlag(flags, FLAG_0)) {
                stream.writeString(active_provider);
            }
            if (hasFlag(flags, FLAG_1)) {
                stream.writeString(model);
            }
            if (hasFlag(flags, FLAG_2)) {
                stream.writeString(model_name);
            }
            if (hasFlag(flags, FLAG_3)) {
                stream.writeString(effort);
            }
        }
    }

    public static class agentModel extends TLObject {
        public static final int constructor = 0xd5d43c2a;

        public int flags;
        public boolean effort_supported;
        public String id;
        public String name;
        public String description;
        public long icon_emoji_id;

        public static agentModel TLdeserialize(InputSerializedData stream, int constructor, boolean exception) {
            return TLdeserialize(agentModel.class, constructor == agentModel.constructor ? new agentModel() : null, stream, constructor, exception);
        }

        @Override
        public void readParams(InputSerializedData stream, boolean exception) {
            flags = stream.readInt32(exception);
            effort_supported = hasFlag(flags, FLAG_2);
            id = stream.readString(exception);
            name = stream.readString(exception);
            if (hasFlag(flags, FLAG_0)) {
                description = stream.readString(exception);
            }
            if (hasFlag(flags, FLAG_1)) {
                icon_emoji_id = stream.readInt64(exception);
            }
        }

        @Override
        public void serializeToStream(OutputSerializedData stream) {
            stream.writeInt32(constructor);
            flags = setFlag(flags, FLAG_0, description != null);
            flags = setFlag(flags, FLAG_2, effort_supported);
            stream.writeInt32(flags);
            stream.writeString(id);
            stream.writeString(name);
            if (hasFlag(flags, FLAG_0)) {
                stream.writeString(description);
            }
            if (hasFlag(flags, FLAG_1)) {
                stream.writeInt64(icon_emoji_id);
            }
        }
    }

    public static class TL_models extends TLObject {
        public static final int constructor = 0x32d50b38;

        public int flags;
        public ArrayList<agentModel> models = new ArrayList<>();
        public String next_offset;

        public static TL_models TLdeserialize(InputSerializedData stream, int constructor, boolean exception) {
            return TLdeserialize(TL_models.class, constructor == TL_models.constructor ? new TL_models() : null, stream, constructor, exception);
        }

        @Override
        public void readParams(InputSerializedData stream, boolean exception) {
            flags = stream.readInt32(exception);
            models = Vector.deserialize(stream, agentModel::TLdeserialize, exception);
            if (hasFlag(flags, FLAG_0)) {
                next_offset = stream.readString(exception);
            }
        }

        @Override
        public void serializeToStream(OutputSerializedData stream) {
            stream.writeInt32(constructor);
            flags = setFlag(flags, FLAG_0, next_offset != null);
            stream.writeInt32(flags);
            Vector.serialize(stream, models);
            if (hasFlag(flags, FLAG_0)) {
                stream.writeString(next_offset);
            }
        }
    }

    public static class updateAgentSettings extends TLRPC.Update {
        public static final int constructor = 0xba97db77;

        public settings settings;

        @Override
        public void readParams(InputSerializedData stream, boolean exception) {
            settings = TL_agent.settings.TLdeserialize(stream, stream.readInt32(exception), exception);
        }

        @Override
        public void serializeToStream(OutputSerializedData stream) {
            stream.writeInt32(constructor);
            settings.serializeToStream(stream);
        }
    }

    public static class getProviders extends TLMethod<Providers> {
        public static final int constructor = 0xce0e7413;

        public long hash;

        @Override
        public Providers deserializeResponseT(InputSerializedData stream, int constructor, boolean exception) {
            return Providers.TLdeserialize(stream, constructor, exception);
        }

        @Override
        public void serializeToStream(OutputSerializedData stream) {
            stream.writeInt32(constructor);
            stream.writeInt64(hash);
        }
    }
    public static class getSettings extends TLMethod<settings> {
        public static final int constructor = 0xfb0f9757;

        @Override
        public settings deserializeResponseT(InputSerializedData stream, int constructor, boolean exception) {
            return settings.TLdeserialize(stream, constructor, exception);
        }

        @Override
        public void serializeToStream(OutputSerializedData stream) {
            stream.writeInt32(constructor);
        }
    }
    public static class connect extends TLMethod<settings> {
        public static final int constructor = 0xff2471ec;

        public String provider;
        public String key;

        @Override
        public settings deserializeResponseT(InputSerializedData stream, int constructor, boolean exception) {
            return settings.TLdeserialize(stream, constructor, exception);
        }

        @Override
        public void serializeToStream(OutputSerializedData stream) {
            stream.writeInt32(constructor);
            stream.writeString(provider);
            stream.writeString(key);
        }
    }
    public static class disconnect extends TLMethod<settings> {
        public static final int constructor = 0x9abcf719;

        public String provider;

        @Override
        public settings deserializeResponseT(InputSerializedData stream, int constructor, boolean exception) {
            return settings.TLdeserialize(stream, constructor, exception);
        }

        @Override
        public void serializeToStream(OutputSerializedData stream) {
            stream.writeInt32(constructor);
            stream.writeString(provider);
        }
    }
    public static class setActiveProvider extends TLMethod<settings> {
        public static final int constructor = 0xbcb25188;

        public String provider;

        @Override
        public settings deserializeResponseT(InputSerializedData stream, int constructor, boolean exception) {
            return settings.TLdeserialize(stream, constructor, exception);
        }

        @Override
        public void serializeToStream(OutputSerializedData stream) {
            stream.writeInt32(constructor);
            stream.writeString(provider);
        }
    }
    public static class getModels extends TLMethod<TL_models> {
        public static final int constructor = 0xe8d52912;

        public String provider;
        public String query;
        public String offset;
        public int limit;

        @Override
        public TL_models deserializeResponseT(InputSerializedData stream, int constructor, boolean exception) {
            return TL_models.TLdeserialize(stream, constructor, exception);
        }

        @Override
        public void serializeToStream(OutputSerializedData stream) {
            stream.writeInt32(constructor);
            int flags = 0;
            flags = setFlag(flags, FLAG_0, query != null);
            flags = setFlag(flags, FLAG_1, offset != null);
            stream.writeInt32(flags);
            stream.writeString(provider);
            if (hasFlag(flags, FLAG_0)) {
                stream.writeString(query);
            }
            if (hasFlag(flags, FLAG_1)) {
                stream.writeString(offset);
            }
            stream.writeInt32(limit);
        }
    }
    public static class setModel extends TLMethod<settings> {
        public static final int constructor = 0x217e5447;

        public String model;

        @Override
        public settings deserializeResponseT(InputSerializedData stream, int constructor, boolean exception) {
            return settings.TLdeserialize(stream, constructor, exception);
        }

        @Override
        public void serializeToStream(OutputSerializedData stream) {
            stream.writeInt32(constructor);
            stream.writeString(model);
        }
    }
    public static class setEffort extends TLMethod<settings> {
        public static final int constructor = 0x78f1d2c7;

        public String effort;

        @Override
        public settings deserializeResponseT(InputSerializedData stream, int constructor, boolean exception) {
            return settings.TLdeserialize(stream, constructor, exception);
        }

        @Override
        public void serializeToStream(OutputSerializedData stream) {
            stream.writeInt32(constructor);
            stream.writeString(effort);
        }
    }

}
