/**
 * ==========================================================
 *  CekHoaks.AI - Bot WhatsApp
 *  Library: whatsapp-web.js
 *  Deploy: Railway.app
 * ==========================================================
 */

const { Client, LocalAuth } = require('whatsapp-web.js');
const qrcode  = require('qrcode-terminal');
const axios   = require('axios');

// ── URL Flask API
const API_URL = process.env.FLASK_API_URL || 'http://localhost:5000';

// ── Inisialisasi WhatsApp Client
const client = new Client({
    authStrategy: new LocalAuth({ dataPath: './wa_session' }),
    puppeteer: {
        headless: true,
        args: [
            '--no-sandbox',
            '--disable-setuid-sandbox',
            '--disable-dev-shm-usage',
            '--disable-accelerated-2d-canvas',
            '--no-first-run',
            '--no-zygote',
            '--single-process',
            '--disable-gpu'
        ]
    }
});

// ── QR Code untuk login
client.on('qr', (qr) => {
    console.log('\n[BOT] Scan QR code ini dengan WhatsApp kamu:\n');
    qrcode.generate(qr, { small: true });
    console.log('\n[BOT] Menunggu scan...\n');
});

// ── Berhasil login
client.on('ready', () => {
    console.log('✓ [BOT] CekHoaks.AI Bot siap!');
    console.log(`✓ [BOT] Terhubung ke API: ${API_URL}`);
    console.log('✓ [BOT] Menunggu pesan masuk...\n');
});

// ── Gagal autentikasi
client.on('auth_failure', (msg) => {
    console.error('[BOT] Autentikasi gagal:', msg);
});

// ── Disconnect
client.on('disconnected', (reason) => {
    console.log('[BOT] Bot terputus:', reason);
    client.initialize();
});

// ── Handler pesan masuk
client.on('message', async (msg) => {
    const body    = msg.body.trim();
    const from    = msg.from;
    const isGroup = msg.from.endsWith('@g.us');

    console.log(`[MSG] Dari: ${from} | Isi: ${body.substring(0, 50)}`);

    if (msg.fromMe) return;

    // ── Command: !cek atau !hoaks
    if (body.startsWith('!cek ') || body.startsWith('!hoaks ')) {
        const teks = body.replace(/^!(cek|hoaks)\s+/i, '').trim();

        if (teks.length < 10) {
            await msg.reply(
                '⚠️ Teks terlalu pendek!\n\n' +
                'Contoh:\n' +
                '_!cek VIRAL!! Vaksin mengandung microchip..._'
            );
            return;
        }

        await msg.reply('🔍 _Sedang menganalisis berita..._');

        try {
            const response = await axios.post(`${API_URL}/analyze`, {
                text: teks
            }, { timeout: 15000 });

            await msg.reply(response.data.wa_reply);

        } catch (error) {
            console.error('[ERROR] API call gagal:', error.message);
            await msg.reply(
                '❌ Maaf, sistem sedang tidak dapat diakses.\n' +
                'Coba lagi dalam beberapa saat.'
            );
        }
        return;
    }

    // ── Command: !cek (reply ke pesan lain)
    if (body.toLowerCase() === '!cek' && msg.hasQuotedMsg) {
        const quotedMsg = await msg.getQuotedMessage();
        const teks      = quotedMsg.body.trim();

        if (teks.length < 10) {
            await msg.reply('⚠️ Pesan yang dikutip terlalu pendek.');
            return;
        }

        await msg.reply('🔍 _Sedang menganalisis pesan yang dikutip..._');

        try {
            const response = await axios.post(`${API_URL}/analyze`, {
                text: teks
            }, { timeout: 15000 });

            await msg.reply(response.data.wa_reply);

        } catch (error) {
            await msg.reply('❌ Gagal menganalisis. Coba lagi.');
        }
        return;
    }

    // ── Command: !bantuan
    if (body === '!bantuan' || body === '!help') {
        const helpMsg =
            '🤖 *CekHoaks.AI Bot*\n' +
            '_Sistem Deteksi Berita Hoaks_\n\n' +
            '📋 *Cara Penggunaan:*\n\n' +
            '`!cek [teks berita]`\n' +
            'Analisis teks berita yang kamu kirim\n\n' +
            '`!cek` _(reply ke pesan)_\n' +
            'Analisis pesan yang dikutip\n\n' +
            '`!bantuan`\n' +
            'Tampilkan pesan ini\n\n' +
            '🏷️ *Hasil Klasifikasi:*\n' +
            '🔴 TERINDIKASI HOAKS\n' +
            '🟡 PERLU VERIFIKASI\n' +
            '🟢 KEMUNGKINAN VALID\n\n' +
            '_Powered by NLP + Naive Bayes + Dataset Komdigi_';

        await msg.reply(helpMsg);
        return;
    }
});

// ── Inisialisasi bot
console.log('🚀 [BOT] Memulai CekHoaks.AI Bot...');
console.log(`🔗 [BOT] API URL: ${API_URL}`);
client.initialize();