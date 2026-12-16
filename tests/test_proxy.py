"""
Metadata:
    Creation Date: 2026-07-07
    Copyright: (C) 2026 by Dave Signer
    Contact: david@opengis.ch

License:
    This program is free software; you can redistribute it and/or modify
    it under the terms of the **GNU General Public License** as published by
    the Free Software Foundation; either version 2 of the License, or
    (at your option) any later version.
"""

import os

from qgis.core import QgsNetworkAccessManager, QgsSettings
from qgis.testing import start_app, unittest

from modelbaker.iliwrapper.globals import DbIliMode
from modelbaker.iliwrapper.ili2dbconfig import (
    BaseConfiguration,
    SchemaImportConfiguration,
)
from modelbaker.utils.qgis_utils import QgisSettingsUtils

start_app()


class TestProxy(unittest.TestCase):
    def setUp(self):
        """Run before each test."""
        self.settings = QgsSettings()
        self.settings.remove("proxy")

    def test_proxy_http_disabled(self):
        self.set_proxy_settings(False, "HttpProxy", "thehttpproxy.ch", "1234")

        args = self.ili2db_args()
        assert "--proxy" not in args
        assert "--proxyPort" not in args

    def test_proxy_http(self):
        self.set_proxy_settings(True, "HttpProxy", "thehttpproxy.ch", "1234")

        args = self.ili2db_args()
        assert self.arg_value(args, "--proxy") == "thehttpproxy.ch"
        assert self.arg_value(args, "--proxyPort") == "1234"

    def test_proxy_default_without_system_proxy(self):
        self.set_proxy_settings(True, "DefaultProxy")

        args = self.ili2db_args()
        assert "--proxy" not in args
        assert "--proxyPort" not in args

    def test_proxy_default_with_system_proxy(self):
        self.set_proxy_settings(True, "DefaultProxy")
        os.environ["http_proxy"] = "http://thesystemproxy.ch:1234"

        args = self.ili2db_args()
        assert self.arg_value(args, "--proxy") == "thesystemproxy.ch"
        assert self.arg_value(args, "--proxyPort") == "1234"

    def test_proxy_default_disabled_with_system_proxy(self):
        self.set_proxy_settings(False, "DefaultProxy")
        os.environ["http_proxy"] = "http://thesystemproxy.ch:1234"

        args = self.ili2db_args()
        assert "--proxy" not in args
        assert "--proxyPort" not in args

    def test_proxy_default_with_system_proxy_without_port(self):
        self.set_proxy_settings(True, "DefaultProxy")
        os.environ["http_proxy"] = "http://thesystemproxy.ch"

        args = self.ili2db_args()
        assert self.arg_value(args, "--proxy") == "thesystemproxy.ch"
        assert "--proxyPort" not in args

    def test_proxy_default_with_https_system_proxy(self):
        self.set_proxy_settings(True, "DefaultProxy")
        os.environ["https_proxy"] = "http://thehttpssystemproxy.ch:1235"

        args = self.ili2db_args()
        assert self.arg_value(args, "--proxy") == "thehttpssystemproxy.ch"
        assert self.arg_value(args, "--proxyPort") == "1235"

    def set_proxy_settings(self, enabled, proxy_type, host="", port=""):
        self.settings.setValue("proxy/proxy-enabled", enabled)
        self.settings.setValue("proxy/proxy-type", proxy_type)
        self.settings.setValue("proxy/proxy-host", host)
        self.settings.setValue("proxy/proxy-port", port)
        # > QGIS 4 settings
        self.settings.setValue("proxy/proxyEnabled", enabled)
        self.settings.setValue("proxy/proxyType", proxy_type)
        self.settings.setValue("proxy/proxyHost", host)
        self.settings.setValue("proxy/proxyPort", port)

    def ili2db_args(self):
        configuration = SchemaImportConfiguration()
        configuration.tool = DbIliMode.ili2gpkg
        configuration.dbfile = "/tmp/data.gpkg"
        configuration.base_configuration = BaseConfiguration()
        # the fallback proxy is only updated on setup (in QGIS on start/options save)
        QgsNetworkAccessManager.instance().setupDefaultProxyAndCache()
        (
            configuration.proxy_host,
            configuration.proxy_port,
        ) = QgisSettingsUtils.proxy_settings()
        return configuration.to_ili2db_args()

    def arg_value(self, args, key):
        assert key in args
        return args[args.index(key) + 1]

    def tearDown(self):
        """Run after each test."""
        self.settings.remove("proxy")
        os.environ.pop("http_proxy", None)
        os.environ.pop("https_proxy", None)
