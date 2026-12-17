import os
from abc import abstractmethod

from qgis.core import (
    QgsApplication,
    QgsProcessingAlgorithm,
    QgsProcessingOutputBoolean,
    QgsProcessingOutputNumber,
    QgsProcessingOutputString,
    QgsProcessingParameterAuthConfig,
    QgsProcessingParameterBoolean,
    QgsProcessingParameterEnum,
    QgsProcessingParameterFile,
    QgsProcessingParameterFileDestination,
    QgsProcessingParameterNumber,
    QgsProcessingParameterString,
)
from qgis.PyQt.QtCore import QCoreApplication, QSettings
from qgis.PyQt.QtGui import QIcon

from ..iliwrapper.globals import DbIliMode
from ..iliwrapper.ili2dbconfig import BaseConfiguration
from ..utils.db_utils import get_authconfig_map, get_service_config
from ..utils.qgis_utils import QgisSettingsUtils


class Ili2dbAlgorithm(QgsProcessingAlgorithm):
    def __init__(self):
        super().__init__()

        self._ili2dbtool: DbIliMode = None

    def group(self):
        return self.tr("ili2db")

    def groupId(self):
        return "ili2db"

    def icon(self):
        return QIcon(os.path.join(os.path.dirname(__file__), "images/interlis.png"))

    def tr(self, string):
        return QCoreApplication.translate("Processing", string)

    def createInstance(self):
        return self.__class__()

    @abstractmethod
    def connection_input_params(self):
        return []

    @abstractmethod
    def connection_output_params(self):
        return []

    @abstractmethod
    def get_db_configuration_from_input(self, parameters, context, configuration):
        return False

    @abstractmethod
    def get_output_from_db_configuration(self, configuration):
        return {}

    @abstractmethod
    def get_settings_configuration_from_input(self, parameters, context, configuration):
        return

    def current_baseconfig(self):
        baseconfig = BaseConfiguration()
        settings = QSettings()
        settings.beginGroup("QgisModelBaker/ili2db")
        baseconfig.restore(settings)
        return baseconfig

    def get_configuration_from_qgis_system(self, configuration):
        # we consider the proxy settings from the qgis settings
        (
            configuration.proxy_host,
            configuration.proxy_port,
        ) = QgisSettingsUtils.proxy_settings()

        # on pg we consider the user account name as fallback
        if configuration.tool & DbIliMode.pg:
            if not configuration.db_use_super_login and not configuration.dbusr:
                configuration.dbusr = QgsApplication.userLoginName()

    def ili2dbtool(self):
        return self._ili2dbtool


class Ili2pgAlgorithm(Ili2dbAlgorithm):
    SERVICE = "SERVICE"
    HOST = "HOST"
    DBNAME = "DBNAME"
    PORT = "PORT"
    USER = "USER"
    PASSWORD = "PASSWORD"  # nosec # pragma: allowlist secret
    SCHEMA = "SCHEMA"
    SSLMODE = "SSLMODE"
    USESUPERUSER = "USESUPERUSER"
    AUTHCFG = "AUTHCFG"

    def __init__(self):
        super().__init__()
        self._ili2dbtool = DbIliMode.ili2pg

    def connection_input_params(self):
        params = []

        service_param = QgsProcessingParameterString(
            self.SERVICE,
            self.tr("Service"),
            None,
            optional=True,
        )
        service_param.setHelp(self.tr("The PostgreSQL service config file."))
        params.append(service_param)

        host_param = QgsProcessingParameterString(
            self.HOST,
            self.tr("Host"),
            defaultValue="localhost",
            optional=True,
        )
        host_param.setHelp(
            self.tr("The host of the database server. By default is localhost.")
        )
        params.append(host_param)

        port_param = QgsProcessingParameterNumber(
            self.PORT,
            self.tr("Port"),
            type=QgsProcessingParameterNumber.Type.Integer,
            defaultValue=5432,
            optional=True,
        )
        port_param.setHelp(
            self.tr("The port of the database server. By default is 5432.")
        )
        params.append(port_param)

        dbname_param = QgsProcessingParameterString(
            self.DBNAME,
            self.tr("Database"),
            defaultValue=None,
            optional=True,
        )
        dbname_param.setHelp(self.tr("The database name. The database should exist."))
        params.append(dbname_param)

        schema_param = QgsProcessingParameterString(
            self.SCHEMA,
            self.tr("Schema"),
            defaultValue=None,
            optional=True,
        )
        schema_param.setHelp(self.tr("The database schema."))
        params.append(schema_param)

        sslmode_param = QgsProcessingParameterEnum(
            self.SSLMODE,
            self.tr("SSL Mode"),
            ["disable", "allow", "prefer", "require", "verify-ca", "verify-full"],
            defaultValue=None,
            optional=True,
            usesStaticStrings=True,
        )
        sslmode_param.setHelp(self.tr("The SSL mode if needed."))
        params.append(sslmode_param)
        user_param = QgsProcessingParameterString(
            self.USER,
            self.tr("User"),
            defaultValue=None,
            optional=True,
        )
        user_param.setHelp(self.tr("The user to access the database."))
        params.append(user_param)

        password_param = QgsProcessingParameterString(
            self.PASSWORD,
            self.tr("Password"),
            defaultValue=None,
            optional=True,
        )
        password_param.setHelp(self.tr("The password of the user."))
        params.append(password_param)

        usesuperuser_param = QgsProcessingParameterBoolean(
            self.USESUPERUSER,
            self.tr("Use superuser login from the settings"),
            defaultValue=False,
        )
        usesuperuser_param.setHelp(
            self.tr("Excecute the task with the super user login from the settings")
        )
        params.append(usesuperuser_param)

        authcfg_param = QgsProcessingParameterAuthConfig(
            self.AUTHCFG,
            self.tr("Authentication"),
            defaultValue=None,
            optional=True,
        )
        authcfg_param.setHelp(
            self.tr(
                "When choosing a QGIS Authentication you don't need user and password."
            )
        )
        params.append(authcfg_param)

        return params

    def connection_output_params(self):
        params = []

        # outputs for pass through
        params.append(QgsProcessingOutputString(self.SERVICE, self.tr("Service")))
        params.append(QgsProcessingOutputString(self.HOST, self.tr("Host")))
        params.append(QgsProcessingOutputString(self.DBNAME, self.tr("Database")))
        params.append(QgsProcessingOutputNumber(self.PORT, self.tr("Port")))
        params.append(QgsProcessingOutputString(self.USER, self.tr("User")))
        params.append(QgsProcessingOutputString(self.PASSWORD, self.tr("Password")))
        params.append(QgsProcessingOutputString(self.SCHEMA, self.tr("Schema")))
        params.append(QgsProcessingOutputString(self.SSLMODE, self.tr("SSL Mode")))
        params.append(
            QgsProcessingOutputBoolean(self.USESUPERUSER, self.tr("Use Superuser"))
        )
        params.append(
            QgsProcessingOutputString(self.AUTHCFG, self.tr("Authentication"))
        )
        return params

    def get_db_configuration_from_input(self, parameters, context, configuration):
        """
        Returns true if mandatory parameters are given
        """

        configuration.dbservice = self.parameterAsString(
            parameters, self.SERVICE, context
        )
        service_map, _ = get_service_config(configuration.dbservice)

        if self.parameterAsString(parameters, self.AUTHCFG, context):
            configuration.dbauthid = self.parameterAsString(
                parameters, self.AUTHCFG, context
            )  # needed for passthroug
            authconfig_map = get_authconfig_map(configuration.dbauthid)
            configuration.dbusr = authconfig_map.get("username")
            configuration.dbpwd = authconfig_map.get("password")
        else:
            configuration.dbusr = self.parameterAsString(
                parameters, self.USER, context
            ) or service_map.get("user")
            configuration.dbpwd = self.parameterAsString(
                parameters, self.PASSWORD, context
            ) or service_map.get("password")
        configuration.dbhost = self.parameterAsString(
            parameters, self.HOST, context
        ) or service_map.get("host")
        configuration.dbport = str(
            self.parameterAsInt(parameters, self.PORT, context)
        ) or service_map.get("port")
        configuration.database = self.parameterAsString(
            parameters, self.DBNAME, context
        ) or service_map.get("dbname")
        configuration.dbschema = self.parameterAsString(
            parameters, self.SCHEMA, context
        )
        configuration.sslmode = self.parameterAsEnum(parameters, self.SSLMODE, context)
        configuration.db_use_super_login = self.parameterAsBoolean(
            parameters, self.USESUPERUSER, context
        )
        valid = bool(
            configuration.dbhost and configuration.database and configuration.dbschema
        )
        return valid

    def get_output_from_db_configuration(self, configuration):
        """
        Returns an output map
        """

        output_map = {
            self.SERVICE: configuration.dbservice,
            self.HOST: configuration.dbhost,
            self.DBNAME: configuration.database,
            self.PORT: configuration.dbport,
            self.USER: configuration.dbusr,
            self.PASSWORD: configuration.dbpwd,
            self.SCHEMA: configuration.dbschema,
            self.SSLMODE: configuration.sslmode,
            self.USESUPERUSER: configuration.db_use_super_login,
            self.AUTHCFG: configuration.dbauthid,
        }
        return output_map


class Ili2gpkgAlgorithm(Ili2dbAlgorithm):

    DBPATH = "DBPATH"

    def __init__(self):
        super().__init__()
        self._db_file_should_exist = True
        self._ili2dbtool = DbIliMode.ili2gpkg

    def connection_input_params(self):
        params = []

        if self._db_file_should_exist:
            dbpath_param = QgsProcessingParameterFile(
                self.DBPATH,
                self.tr("Database File Path"),
                defaultValue=None,
                optional=False,
                fileFilter="GPKG files (*.gpkg)",
            )
        else:
            dbpath_param = QgsProcessingParameterFileDestination(
                self.DBPATH,
                self.tr("Database File Path"),
                fileFilter="GPKG files (*.gpkg)",
                defaultValue=None,
                optional=False,
            )

        dbpath_param.setHelp(self.tr("The database file path (*.gpkg)."))
        params.append(dbpath_param)

        return params

    def connection_output_params(self):
        params = []

        params.append(
            QgsProcessingOutputString(self.DBPATH, self.tr("Database File Path"))
        )

        return params

    def get_db_configuration_from_input(self, parameters, context, configuration):
        """
        Returns true if mandatory parameters are given
        """
        valid = False
        dbpath = self.parameterAsFile(parameters, self.DBPATH, context)
        if dbpath and dbpath.endswith(".gpkg"):
            configuration.dbfile = dbpath
            valid = True
        return valid

    def get_output_from_db_configuration(self, configuration):
        """
        Returns an output map
        """

        output_map = {self.DBPATH: configuration.dbfile}
        return output_map
